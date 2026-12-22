FROM python:3.13-alpine
RUN apk add --no-cache wireguard-tools-wg iproute2 nftables
COPY edge.py /edge.py
ENTRYPOINT ["python3", "-IB", "/edge.py"]
