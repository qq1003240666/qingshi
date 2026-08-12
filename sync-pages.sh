cd qingshi-pages
npm run build
scp -r ./dist/* root@118.24.79.81:/root/qingshi/qingshi-pages

ssh root@118.24.79.81 "cd /root/qingshi/qingshi-pages && sh ./upload.sh"