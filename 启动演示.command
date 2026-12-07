#!/bin/zsh
# 双击启动《珞珈学业智能体》演示；终端窗口关闭即停止服务。
cd "$(dirname "$0")" || exit 1
if lsof -tiTCP:8787 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "服务已在运行：http://127.0.0.1:8787"
  open http://127.0.0.1:8787
  exit 0
fi
(sleep 1.2; open http://127.0.0.1:8787) &
exec python3 server.py --port 8787
