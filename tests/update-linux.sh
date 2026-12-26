#!/bin/bash
# Runs tests/update.cjs on a Debian or Ubuntu version, with systemd running.
# Usage: tests/update-linux.sh debian:13
set -euo pipefail
name=stillvale-update-${1//[:.]/-}
node=$(dirname "$(dirname "$(realpath "$(command -v node)")")")
docker build -t "$name" - <<DOCKERFILE
FROM $1
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
  systemd systemd-sysv dbus dbus-x11 xvfb xauth procps ca-certificates sudo
RUN useradd -m tester && echo "tester ALL=(ALL) NOPASSWD: ALL" >/etc/sudoers.d/tester
# Containers forbid packages from starting services. A real computer does not.
RUN rm -f /usr/sbin/policy-rc.d
CMD ["/sbin/init"]
DOCKERFILE
docker run -d --name "$name" --privileged --cgroupns=host -v /sys/fs/cgroup:/sys/fs/cgroup \
  --tmpfs /run --tmpfs /run/lock -v "$PWD:/work" -v "$node:/node:ro" "$name"
trap 'docker rm -f "$name" >/dev/null' EXIT
timeout 60 bash -c 'until docker exec "$0" systemctl is-system-running 2>/dev/null | grep -qE "running|degraded"; do sleep 1; done' "$name"
docker exec -w /work "$name" sh -c \
  'PATH=/node/bin:$PATH exec dbus-run-session -- xvfb-run -a -s "-screen 0 1280x900x24" node tests/update.cjs' || {
  docker exec "$name" journalctl --no-pager -u stillvale-update.service | tail -40
  docker exec "$name" tail -40 /tmp/stillvale-update-test.log
  exit 1
}
