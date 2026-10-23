青史重构项目


目的 
1. 优化前后端代码 优化减少部分重复代码，和数据库设计
2. 重新梳理业务逻辑并生成文档


迁移环境

采用蓝绿发布
mongodb 复用 现有集群  数据库 使用新库

代码运行环境
qingshi_dev
nginx 复用 + 证书
只运行 qingshi_app、qingshi_callback、qingshi_work 容器
网络共享 shared-net


qingshi-pages qingshi-web 暂不迁移
api域名使用      https://api.iyouwc.cn
审核回调域名使用  https://api.iyouwc.cn（已合并主服务：/wechat/message_push、/aliyun/message_push）


项目需要按照项目模块说明 一步一个的进行 迁移和建设


