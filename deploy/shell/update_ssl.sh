#!/bin/bash
# 多域名批量SSL证书管理脚本（含证书拷贝+Nginx容器重启）
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
ENV_FILE="${SCRIPT_DIR}/../.env"
TARGET_DOMAINS=()
RENEW_THRESHOLD_DAYS=10
ROOT_CERT_DIR="./ssl"                          # 本地证书生成目录
NGINX_SSL_DIR="../data/nginx/ssl"         # Nginx容器SSL目录
NGINX_DOCKER_DIR="../"          # Nginx docker-compose目录
ACME_SH="./acme.sh-3.0.7/acme.sh"

load_env_config() {
    if [ ! -f "${ENV_FILE}" ]; then
        log "【致命错误】未找到.env文件：${ENV_FILE}"
        exit 1
    fi

    set -a
    # shellcheck disable=SC1090
    . "${ENV_FILE}"
    set +a

    if [ -z "${domain}" ]; then
        log "【致命错误】.env中未配置domain，例如：domain=example.com"
        exit 1
    fi

    export DP_Id="${DP_Id}"
    export DP_Key="${DP_Key}"
    TARGET_DOMAINS=("${domain}"  "www.${domain}" "api.${domain}" "mediaauditcallback.${domain}" "oss.${domain}" "pages.${domain}")
}

# 日志函数
log() {
    local msg="[$(date +'%Y-%m-%d %H:%M:%S')] $1"
    echo -e "${msg}"
    echo -e "${msg}" >> "${ROOT_CERT_DIR}/cert_manage.log"
}

# 初始化
init() {
    load_env_config

    # 创建本地证书目录和日志
    mkdir -p "${ROOT_CERT_DIR}"
    touch "${ROOT_CERT_DIR}/cert_manage.log"

    # 创建Nginx SSL目录（确保存在）
    mkdir -p "${NGINX_SSL_DIR}"
    log "✅ Nginx SSL目录已准备：${NGINX_SSL_DIR}"

    # 检查acme.sh
    if [ ! -f "${ACME_SH}" ]; then
        log "【致命错误】acme.sh不存在：${ACME_SH}"
        exit 1
    fi
    chmod +x "${ACME_SH}"

    # 检查DNSPod密钥
    if [ -z "${DP_Id}" ] || [ -z "${DP_Key}" ]; then
        log "【致命错误】未配置DNSPod API密钥！"
        exit 1
    fi

    # 检查Nginx docker目录
    if [ ! -d "${NGINX_DOCKER_DIR}" ]; then
        log "【警告】Nginx docker目录不存在：${NGINX_DOCKER_DIR}"
        log "【警告】容器重启步骤将跳过"
    fi

    log "===== 初始化完成，开始处理域名列表 ====="
    log "待处理域名：${TARGET_DOMAINS[*]}"
    log "更新阈值：${RENEW_THRESHOLD_DAYS}天"
    log "本地证书目录：${ROOT_CERT_DIR}"
    log "Nginx SSL目录：${NGINX_SSL_DIR}"
}

# 检查单个域名证书到期时间（返回：0=需要更新，1=无需更新）
check_domain_cert() {
    local domain=$1
    local need_renew=1  # 默认需要更新
    local cert_dir="${ROOT_CERT_DIR}/${domain}"
    local cert_file="${cert_dir}/fullchain.cer"

    # 检查本地证书
    if [ -f "${cert_file}" ]; then
        local expiry_str=$(openssl x509 -in "${cert_file}" -noout -dates 2>/dev/null | grep -i notafter | cut -d= -f2 | xargs)
        local expiry_ts=$(date -d "${expiry_str}" +%s 2>/dev/null)
        local current_ts=$(date +%s)

        if [ -n "${expiry_ts}" ]; then
            local remaining_days=$(( (expiry_ts - current_ts) / 86400 ))
            log "【${domain}】本地证书剩余有效期：${remaining_days}天"

            if [ ${remaining_days} -le ${RENEW_THRESHOLD_DAYS} ]; then
                need_renew=0  # 需要更新，返回0
                log "【${domain}】证书即将过期（≤${RENEW_THRESHOLD_DAYS}天），需要更新"
            else
                need_renew=1  # 无需更新，返回1
                log "【${domain}】证书有效期充足，无需更新"
            fi
        else
            need_renew=0
            log "【${domain}】无法解析本地证书到期时间，强制更新"
        fi
    else
        # 无本地证书，检查公网证书
        log "【${domain}】未找到本地证书，检查公网证书..."
        local temp_cert=$(mktemp)
        if echo | openssl s_client -servername "${domain}" -connect "${domain}:443" 2>/dev/null 1>/dev/null | openssl x509 -out "${temp_cert}" 2>/dev/null 1>/dev/null; then
            local expiry_str=$(openssl x509 -in "${temp_cert}" -noout -dates 2>/dev/null | grep -i notafter | cut -d= -f2 | xargs)
            local expiry_ts=$(date -d "${expiry_str}" +%s 2>/dev/null)
            local current_ts=$(date +%s)

            if [ -n "${expiry_ts}" ]; then
                local remaining_days=$(( (expiry_ts - current_ts) / 86400 ))
                log "【${domain}】公网证书剩余有效期：${remaining_days}天"

                if [ ${remaining_days} -le ${RENEW_THRESHOLD_DAYS} ]; then
                    need_renew=0
                    log "【${domain}】公网证书即将过期，需要更新"
                else
                    need_renew=1
                    log "【${domain}】公网证书有效期充足，无需更新"
                fi
            else
                need_renew=0
                log "【${domain}】无法解析公网证书，强制更新"
            fi
            rm -f "${temp_cert}"
        else
            need_renew=0
            log "【${domain}】未检测到公网证书，需要申请新证书"
        fi
    fi

    return ${need_renew}
}

# 生成单个域名的Nginx格式证书
generate_domain_cert() {
    local domain=$1
    local cert_dir="${ROOT_CERT_DIR}/${domain}"
    local nginx_domain_dir="${NGINX_SSL_DIR}/${domain}"
    mkdir -p "${cert_dir}"

    log "===== 开始为【${domain}】生成证书 ====="
    # 强制生成证书（DNSPod自动验证）
    "${ACME_SH}" --issue --dns dns_dp -d "${domain}" --server letsencrypt --dnssleep 60 --force

    if [ $? -ne 0 ]; then
        log "【${domain}】❌ 证书生成失败！请检查DNSPod密钥或域名归属"
        return 1
    fi

    # 安装Nginx格式证书到本地目录
    "${ACME_SH}" --install-cert -d "${domain}" \
        --key-file "${cert_dir}/private.key" \
        --fullchain-file "${cert_dir}/fullchain.cer"

    if [ -f "${cert_dir}/private.key" ] && [ -f "${cert_dir}/fullchain.cer" ]; then
        log "【${domain}】✅ 证书生成成功！存储路径：${cert_dir}"

        # 拷贝证书到Nginx SSL目录
        mkdir -p "${nginx_domain_dir}"
        cp -f "${cert_dir}/private.key" "${nginx_domain_dir}/"
        cp -f "${cert_dir}/fullchain.cer" "${nginx_domain_dir}/"

        if [ $? -eq 0 ]; then
            log "【${domain}】✅ 证书已拷贝到Nginx目录：${nginx_domain_dir}"
            # 列出拷贝后的文件，确认成功
            ls -l "${nginx_domain_dir}"
        else
            log "【${domain}】❌ 证书拷贝失败！"
            return 1
        fi

        log "【${domain}】Nginx配置示例："
        log "  ssl_certificate     ${nginx_domain_dir}/fullchain.cer;"
        log "  ssl_certificate_key ${nginx_domain_dir}/private.key;"
        return 0
    else
        log "【${domain}】❌ 证书安装失败！"
        return 1
    fi
}

# 重启Nginx容器
restart_nginx_container() {
    log "\n===== 开始重启Nginx容器 ====="
    if [ ! -d "${NGINX_DOCKER_DIR}" ]; then
        log "❌ Nginx docker目录不存在：${NGINX_DOCKER_DIR}"
        log "❌ 容器重启步骤跳过"
        return 1
    fi

    # 进入docker目录并重启容器
    cd "${NGINX_DOCKER_DIR}" || {
        log "❌ 无法进入Nginx docker目录：${NGINX_DOCKER_DIR}"
        return 1
    }

    # 注意：是docker-compose（你写的comupse是笔误）
    docker-compose restart

    if [ $? -eq 0 ]; then
        log "✅ Nginx容器重启成功！"
    else
        log "❌ Nginx容器重启失败！请检查docker-compose.yml文件"
        return 1
    fi

    # 回到原目录
    cd - >/dev/null 2>&1
}

# 主流程
main() {
    init
    local has_updated=0  # 标记是否有证书更新

    # 遍历所有域名
    for domain in "${TARGET_DOMAINS[@]}"; do
        log "\n===== 处理域名：${domain} ====="
        # 修复条件判断：返回0时执行生成
        if check_domain_cert "${domain}"; then
            generate_domain_cert "${domain}"
            if [ $? -eq 0 ]; then
                has_updated=1  # 有证书更新，标记为1
            fi
        fi
    done

    # 只有当有证书更新时，才重启Nginx容器
    if [ ${has_updated} -eq 1 ]; then
        restart_nginx_container
    else
        log "\n===== 无证书需要更新，跳过Nginx容器重启 ====="
    fi

    log "\n===== 所有域名处理完成 ====="
    log "📁 本地证书根目录：${ROOT_CERT_DIR}"
    log "📁 Nginx SSL证书目录：${NGINX_SSL_DIR}"
    log "🔍 本地证书列表："
    ls -l "${ROOT_CERT_DIR}"
    log "🔍 Nginx证书列表："
    ls -l "${NGINX_SSL_DIR}"
}

# 执行主流程
main
