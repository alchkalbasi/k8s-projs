FROM busybox:1.37

WORKDIR /www
COPY 2048/index.html 2048/favicon.ico 2048/LICENSE.txt ./
COPY 2048/js/ ./js/
COPY 2048/meta/ ./meta/
COPY 2048/style/main.css ./style/
COPY 2048/style/fonts/ ./style/fonts/

USER 10001:10001
EXPOSE 8080
CMD ["httpd", "-f", "-p", "8080", "-h", "/www"]
