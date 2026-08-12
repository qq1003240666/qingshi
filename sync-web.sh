cd qingshi-web
npm run build
scp -r ./dist/* root@118.24.79.81:/root/qingshi/qingshi-web

ssh root@118.24.79.81 "cd /root/qingshi/qingshi-web && sh ./upload.sh"
