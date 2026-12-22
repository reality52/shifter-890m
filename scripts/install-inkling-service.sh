#!/bin/sh
# Install a systemd unit that starts shifter-890m Inkling and its monitor on boot.
# Run with sudo:  sudo scripts/install-inkling-service.sh
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
UNIT=/etc/systemd/system/shifter-inkling.service

cat > "$UNIT" <<UNIT_EOF
[Unit]
Description=shifter-890m Inkling-2-Mini server (Vulkan, :8000) with status monitor (:8090)
After=network.target

[Service]
Type=simple
User=$(id -un)
Group=$(id -gn)
WorkingDirectory=$DIR
Environment=PATH=/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin:/sbin
ExecStart=/bin/sh -c "setsid $DIR/scripts/serve-inkling.sh >> $DIR/serve.log 2>&1 & setsid $DIR/tools/status_server.py >> $DIR/status.log 2>&1"
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT_EOF

systemctl daemon-reload
systemctl enable shifter-inkling.service
systemctl restart shifter-inkling.service
sleep 8
systemctl is-active shifter-inkling.service
echo "api:    $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/v1/models)"
echo "status: $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8090/status)"