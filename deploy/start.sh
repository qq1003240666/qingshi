#!/bin/bash

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
ENV_FILE="${SCRIPT_DIR}/.env"
NGINX_TEMPLATE="${SCRIPT_DIR}/data/nginx/conf.d/80-443.template_conf"
NGINX_CONF="${SCRIPT_DIR}/data/nginx/conf.d/80-443.conf"
MONGO_KEYFILE="${SCRIPT_DIR}/data/mongodb/keyfile"
DOCKERFILE_DIR="${SCRIPT_DIR}/dockerFile"
SHELL_DIR="${SCRIPT_DIR}/shell"
DOCKERFILE_PATH=""
APP_IMAGE_NAME="qingshiapp:v1"
COMPOSE_BIN=""
SKIP_BUILD=0
SKIP_UP=0
RENDER_ONLY=0

log() {
    printf '[%s] %s\n' "$(date +'%Y-%m-%d %H:%M:%S')" "$1"
}

usage() {
    cat <<'EOF'
用法：bash start.sh [选项]

选项：
  --render-only  只生成 Nginx 配置，不执行构建和启动
  --skip-build   跳过应用镜像构建
  --skip-up      跳过 docker compose 启动
EOF
}

parse_args() {
    while [ $# -gt 0 ]; do
        case "$1" in
            --render-only)
                RENDER_ONLY=1
                SKIP_BUILD=1
                SKIP_UP=1
                ;;
            --skip-build)
                SKIP_BUILD=1
                ;;
            --skip-up)
                SKIP_UP=1
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                log "未知参数：$1"
                usage
                exit 1
                ;;
        esac
        shift
    done
}

load_env() {
    local sanitized_env

    if [ ! -f "${ENV_FILE}" ]; then
        log "未找到环境变量文件：${ENV_FILE}"
        exit 1
    fi

    sanitized_env=$(mktemp)
    tr -d '\r' < "${ENV_FILE}" > "${sanitized_env}"

    set -a
    # shellcheck disable=SC1090
    . "${sanitized_env}"
    set +a
    rm -f "${sanitized_env}"

    if [ -z "${MONGO_INITDB_ROOT_USERNAME:-}" ] || [ -z "${MONGO_INITDB_ROOT_PASSWORD:-}" ]; then
        log ".env 中缺少 MongoDB 账号配置"
        exit 1
    fi

    if [ -z "${domain:-}" ]; then
        log ".env 中缺少 domain 配置，例如：domain=example.com"
        exit 1
    fi
}

ensure_dirs() {
    mkdir -p "${SCRIPT_DIR}/data/mongodb" "${SCRIPT_DIR}/data/nginx/conf.d" "${SCRIPT_DIR}/data/nginx/ssl" "${SCRIPT_DIR}/data/app" "${SCRIPT_DIR}/logs/nginx" "${SCRIPT_DIR}/backup"
}

prepare_mongo_keyfile() {
    if [ ! -f "${MONGO_KEYFILE}" ]; then
        log "生成 MongoDB 副本集 keyfile"
        openssl rand -base64 741 > "${MONGO_KEYFILE}"
    fi

    chmod 400 "${MONGO_KEYFILE}" 2>/dev/null || true
}

render_nginx_conf() {
    local template_content

    if [ ! -f "${NGINX_TEMPLATE}" ]; then
        log "未找到 Nginx 模板：${NGINX_TEMPLATE}"
        exit 1
    fi

    template_content=$(<"${NGINX_TEMPLATE}")
    template_content=${template_content//\{domain\}/${domain}}
    printf '%s\n' "${template_content}" > "${NGINX_CONF}"
    log "已生成 Nginx 配置：${NGINX_CONF}"
}

build_app_image() {
    if [ ${SKIP_BUILD} -eq 1 ]; then
        log "已跳过应用镜像构建"
        return
    fi

    if ! command -v docker >/dev/null 2>&1; then
        log "未检测到 docker，无法构建应用镜像"
        exit 1
    fi

    if [ -f "${DOCKERFILE_DIR}/Dockerfile" ]; then
        DOCKERFILE_PATH="${DOCKERFILE_DIR}/Dockerfile"
    elif [ -f "${DOCKERFILE_DIR}/DockerFile" ]; then
        DOCKERFILE_PATH="${DOCKERFILE_DIR}/DockerFile"
    else
        log "未找到 Dockerfile：${DOCKERFILE_DIR}/Dockerfile 或 ${DOCKERFILE_DIR}/DockerFile"
        exit 1
    fi

    log "开始构建应用镜像：${APP_IMAGE_NAME}"
    (
        cd "${DOCKERFILE_DIR}"
        docker build -f "${DOCKERFILE_PATH}" -t "${APP_IMAGE_NAME}" .
    )
}

detect_compose_bin() {
    if command -v docker >/dev/null 2>&1; then
        COMPOSE_BIN="docker compose"
        return
    fi

    if command -v docker-compose >/dev/null 2>&1; then
        COMPOSE_BIN="docker-compose"
        return
    fi

    log "未检测到 docker compose 或 docker-compose，无法启动服务"
    exit 1
}

compose_cmd() {
    if [ "${COMPOSE_BIN}" = "docker compose" ]; then
        docker compose -f "${SCRIPT_DIR}/docker-compose.yaml" --env-file "${ENV_FILE}" "$@"
        return
    fi

    if [ "${COMPOSE_BIN}" = "docker-compose" ]; then
        docker-compose -f "${SCRIPT_DIR}/docker-compose.yaml" --env-file "${ENV_FILE}" "$@"
        return
    fi

    detect_compose_bin
    compose_cmd "$@"
}

docker_exec_mongo() {
    local container_name="$1"
    local js_code="$2"

    docker exec "${container_name}" mongosh --quiet --eval "${js_code}"
}

docker_exec_mongo_auth() {
    local container_name="$1"
    local js_code="$2"

    docker exec "${container_name}" mongosh --quiet \
        --username "${MONGO_INITDB_ROOT_USERNAME}" \
        --password "${MONGO_INITDB_ROOT_PASSWORD}" \
        --authenticationDatabase admin \
        --eval "${js_code}"
}

docker_exec_mongo_with_fallback() {
    local container_name="$1"
    local js_code="$2"

    if docker_exec_mongo_auth "${container_name}" "${js_code}" >/dev/null 2>&1; then
        docker_exec_mongo_auth "${container_name}" "${js_code}"
        return
    fi

    docker_exec_mongo "${container_name}" "${js_code}"
}

mongo_exec() {
    docker_exec_mongo_with_fallback "mongo_rs1" "$1"
}

escape_js_string() {
    local value="$1"

    value=${value//\\/\\\\}
    value=${value//\"/\\\"}
    value=${value//$'\n'/\\n}
    value=${value//$'\r'/\\r}
    printf '%s' "${value}"
}

wait_for_mongo() {
    local attempt=1
    local max_attempts=30

    log "等待 MongoDB 主节点可连接"
    while [ ${attempt} -le ${max_attempts} ]; do
        if docker exec mongo_rs1 sh -lc 'command -v mongosh >/dev/null 2>&1' >/dev/null 2>&1 && \
           docker_exec_mongo "mongo_rs1" 'db.adminCommand({ ping: 1 }).ok' >/dev/null 2>&1; then
            return
        fi

        sleep 2
        attempt=$((attempt + 1))
    done

    log "MongoDB 启动超时，请检查容器日志"
    exit 1
}

wait_for_replica_members() {
    local attempt=1
    local max_attempts=30
    local probe_result
    local healthy_count

    log "等待 MongoDB 副本集成员网络就绪"
    while [ ${attempt} -le ${max_attempts} ]; do
        probe_result=$(docker_exec_mongo "mongo_rs1" 'print(new Mongo("mongodb://mongo_rs1:27017").getDB("admin").runCommand({ ping: 1 }).ok); print(new Mongo("mongodb://mongo_rs2:27017").getDB("admin").runCommand({ ping: 1 }).ok); print(new Mongo("mongodb://mongo_rs3:27017").getDB("admin").runCommand({ ping: 1 }).ok);' 2>/dev/null || true)
        healthy_count=$(printf '%s\n' "${probe_result}" | grep -c '^1$' || true)
        if [ "${healthy_count}" -eq 3 ]; then
            return
        fi

        sleep 2
        attempt=$((attempt + 1))
    done

    log "MongoDB 副本集成员网络未全部就绪，请检查容器状态"
    exit 1
}

ensure_replica_set() {
    local rs_state
    local init_js

    wait_for_mongo
    wait_for_replica_members
    rs_state=$(mongo_exec 'try { print(rs.status().ok) } catch (e) { print("NOT_INITIALIZED") }' | tr -d '\r')

    if printf '%s' "${rs_state}" | grep -q '1'; then
        log "MongoDB 副本集已存在，跳过初始化"
        return
    fi

    log "检测到 MongoDB 副本集未初始化，开始创建 rs0"
    init_js='rs.initiate({ _id: "rs0", members: [ { _id: 0, host: "mongo_rs1:27017" }, { _id: 1, host: "mongo_rs2:27017" }, { _id: 2, host: "mongo_rs3:27017" } ] })'
    mongo_exec "${init_js}" >/dev/null
    log "MongoDB 副本集创建完成"
}

wait_for_primary() {
    local attempt=1
    local max_attempts=60
    local primary_name

    log "等待 MongoDB 主节点选举完成" >&2
    while [ ${attempt} -le ${max_attempts} ]; do
        primary_name=$(mongo_exec 'try { const hello = db.hello(); if (hello.isWritablePrimary) { print(db.hostInfo().system.hostname); } else if (hello.primary) { print(hello.primary.split(":")[0]); } } catch (e) {}' 2>/dev/null | tr -d '\r' | grep -E '^mongo_rs[0-9]+$' | tail -n 1 || true)
        if [ -n "${primary_name}" ]; then
            printf '%s\n' "${primary_name}"
            return
        fi

        sleep 2
        attempt=$((attempt + 1))
    done

    log "MongoDB 主节点选举超时，请检查副本集状态" >&2
    exit 1
}

ensure_root_user() {
    local primary_container
    local escaped_username
    local escaped_password
    local ensure_user_js
    local create_user_js

    primary_container=$(wait_for_primary)
    escaped_username=$(escape_js_string "${MONGO_INITDB_ROOT_USERNAME}")
    escaped_password=$(escape_js_string "${MONGO_INITDB_ROOT_PASSWORD}")
    ensure_user_js=$(cat <<EOF
const admin = db.getSiblingDB("admin");
const username = "${escaped_username}";
const password = "${escaped_password}";
const roles = [{ role: "root", db: "admin" }];
const existingUser = admin.getUser(username);

if (existingUser) {
  admin.updateUser(username, { pwd: password, roles });
  print("UPDATED");
} else {
  admin.createUser({ user: username, pwd: password, roles });
  print("CREATED");
}
EOF
)
    create_user_js=$(cat <<EOF
const admin = db.getSiblingDB("admin");
admin.createUser({
  user: "${escaped_username}",
  pwd: "${escaped_password}",
  roles: [{ role: "root", db: "admin" }]
});
print("CREATED");
EOF
)

    log "校验 MongoDB 管理员账号"
    if docker_exec_mongo_auth "${primary_container}" 'db.runCommand({ connectionStatus: 1 }).ok' >/dev/null 2>&1; then
        docker_exec_mongo_auth "${primary_container}" "${ensure_user_js}" >/dev/null
        return
    fi

    if docker_exec_mongo "${primary_container}" "${create_user_js}" >/dev/null 2>&1; then
        return
    fi

    log "MongoDB 管理员账号初始化失败，请检查现有 root 用户与密码是否一致"
    exit 1
}

run_ssl_update() {
    if [ ! -f "${SHELL_DIR}/update_ssl.sh" ]; then
        log "未找到证书脚本：${SHELL_DIR}/update_ssl.sh"
        exit 1
    fi

    log "开始生成或更新 SSL 证书"
    (
        cd "${SHELL_DIR}"
        bash ./update_ssl.sh
    )
}

run_compose() {
    if [ ${SKIP_UP} -eq 1 ]; then
        log "已跳过容器启动"
        return
    fi

    detect_compose_bin
    log "先启动 MongoDB 副本集节点"
    compose_cmd up -d mongo_rs1 mongo_rs2 mongo_rs3
    ensure_replica_set
    ensure_root_user
    log "启动应用与 Nginx 服务"
    compose_cmd up -d qingshiapp nginx
}

main() {
    parse_args "$@"
    load_env
    ensure_dirs
    prepare_mongo_keyfile
    render_nginx_conf

    if [ ${RENDER_ONLY} -eq 1 ]; then
        log "仅生成配置完成"
        exit 0
    fi

    build_app_image
    run_compose
    run_ssl_update
    log "启动流程执行完成"
}

main "$@"

