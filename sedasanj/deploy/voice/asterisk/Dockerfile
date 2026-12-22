FROM andrius/asterisk:20@sha256:f7a56d5fb95f5b3438654e538c975eac4228a58c95bc5195eda0970b01e2106d
USER 1000:999
WORKDIR /home/asterisk
COPY extensions.conf pjsip.conf http.conf modules.ini gateway.py ./
ENTRYPOINT ["python3", "-B", "gateway.py"]
CMD []
