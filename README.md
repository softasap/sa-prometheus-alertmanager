sa-prometheus-alertmanager
==========================

[![CI](https://github.com/softasap/sa-prometheus-alertmanager/actions/workflows/ci.yml/badge.svg)](https://github.com/softasap/sa-prometheus-alertmanager/actions/workflows/ci.yml)

Installs and runs [Prometheus Alertmanager](https://github.com/prometheus/alertmanager)
from the upstream release tarball (works on any systemd distro; alpine is
served via an openrc unit).

Compatible Web-UI:  https://github.com/cloudflare/unsee

Graphing your alerting tree:  https://prometheus.io/webtools/alerting/routing-tree-editor/

Ideas for alerts

Gitlab project:
	https://gitlab.com/gitlab-com/runbooks/tree/master/alerts

rubustperception wiki:
	http://tips.robustperception.io/

Example of usage:

Simple

```YAML

     - {
         role: "sa-prometheus-alertmanager"
       }
```

Advanced

```YAML

roles:

     - {
         role: "sa-prometheus-alertmanager",
         prometheus_alertmanager_user:   prometheus,
         prometheus_alertmanager_group:  prometheus,
         prometheus_alertmanager_base_dir: /opt/prometheus_alertmanager,
         prometheus_alertmanager_version: "0.35.1"
       }
```

Version policy
--------------

The role downloads the upstream release tarball, so the pin tracks the
upstream recommended release. Migrated pin: **0.21.0 (legacy, June 2020) →
0.35.1 (upstream latest, 2026-11-24)**. The download is checksum-verified
against the release's published `sha256sums.txt`
(`prometheus_alertmanager_checksum`). When bumping
`prometheus_alertmanager_version`, take the matching
`alertmanager-<version>.linux-amd64.tar.gz` line from
`https://github.com/prometheus/alertmanager/releases/download/v<version>/sha256sums.txt`
into `prometheus_alertmanager_checksum`.

Notes on installed state
------------------------

Systemd startup file will look like this:

```
# CI/CD managed
# Do NOT modify this file by hand!

[Unit]
Description=Prometheus Alertmanager
After=network-online.target
Wants=network-online.target

[Service]
EnvironmentFile=/etc/prometheus_alertmanager/prometheus_alertmanager_configuration

ExecStart=/opt/prometheus_alertmanager/alertmanager/alertmanager --storage.path=/opt/prometheus_alertmanager/data --config.file=/etc/prometheus_alertmanager/config.yml $OPTIONS
User=prometheus
Group=prometheus

Restart=always
RestartSec=5
TimeoutSec=5

[Install]
WantedBy=multi-user.target
```

On alpine (openrc) the role installs `/etc/init.d/prometheus-alertmanager`
instead, logging to `/var/log/prometheus-alertmanager/`.

The deployed config is validated with `amtool check-config` before any
service restart, so a broken config fails the play instead of killing a
working alertmanager.

```
ls -la /opt/prometheus_alertmanager/data
total 8
drwxr-x--- 2 prometheus prometheus 4096 Jul 18 13:35 .
drwxr-x--- 4 prometheus prometheus 4096 Apr  7 22:03 ..
-rw-r----- 1 prometheus prometheus    0 Jul 18 13:35 nflog
-rw-r----- 1 prometheus prometheus    0 Jul 18 13:35 silences
```

Quick smoke check through the v2 API (fire an alert, see it in the list):

```bash
curl -XPOST http://localhost:9093/api/v2/alerts -H 'Content-Type: application/json' -d '[{
	"labels": {
		"alertname": "smoke1",
		"service": "my-service",
		"severity": "warning",
		"instance": "smoke1.example.net"
	},
	"annotations": {
		"summary": "High latency is high!"
	}
}]'
curl -s http://localhost:9093/api/v2/alerts
```

Reasonable initial config
-------------------------

Take a look on suggested structure for multicomponent product with
notification via slack and email. Route/inhibit matching uses the current
`matchers` syntax — the legacy `match`/`match_re` and
`source_match`/`target_match` keys were removed upstream in 0.27, and the
removed HipChat integration is gone (service shut down in 2019).

```

global:
  resolve_timeout: 5m
  # The smarthost and SMTP sender used for mail notifications.
  smtp_smarthost: 'smtp.gmail.com:587'
  smtp_from: 'email@google.apps'
  smtp_auth_username: 'email@google.apps'
  smtp_auth_password: 'some pass'

templates:
- '/etc/prometheus_alertmanager/template/*.tmpl'

# The root route on which each incoming alert enters.
route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 3h
  receiver: slack-channel
  routes:
    - matchers:
        - service=~"^(foo1|foo2|baz)$"
      receiver: slack-channel
    - matchers:
        - service="database"
      receiver: slack-channel
      group_by: ['alertname', 'cluster', 'database']

inhibit_rules:
  - source_matchers:
      - severity="critical"
    target_matchers:
      - severity="warning"
    equal: ['alertname', 'cluster', 'service']

receivers:
- name: slack-channel
  email_configs:
  - to: customer@domain.com
  - to: team@domain.com
  slack_configs:
# customer slack
  - channel: #notifications
    send_resolved: true
    api_url: https://hooks.slack.com/services/....
    icon_url: https://avatars3.githubusercontent.com/u/4029521
    title: '{{ template "custom_title" . }}'
    text: '{{ template "custom_slack_message" . }}'
# your company ops slack
  - channel: "system_alerts"
    send_resolved: true
    api_url: https://hooks.slack.com/services/.....
    icon_url: https://avatars3.githubusercontent.com/u/4029521
    title: '{{ template "custom_title" . }}'
    text: '{{ template "custom_slack_message" . }}'


```



Usage with ansible galaxy workflow
----------------------------------

If you installed the `sa-prometheus-alertmanager` role using the command


`
   ansible-galaxy install softasap.sa-prometheus-alertmanager
`

the role will be available in the folder `library/softasap.sa-prometheus-alertmanager`
Please adjust the path accordingly.

```YAML

     - {
         role: "softasap.sa-prometheus-alertmanager"
       }

```



Testing
-------

The role is tested with molecule: `molecule test -s default` runs 4 libvirt
platforms (rocky9 / ubuntu2404 / debian13 with systemd, alpine319 with
openrc), `molecule test -s docker` runs ubuntu containers (safe cgroup-v2
recipe, CI-friendly). The verifier posts a uniquely labeled alert through
the v2 API and asserts it comes back from `GET /api/v2/alerts`, checks the
listener on 9093, the installed version against the pin and runs
`amtool check-config` on the deployed config.

Convenience make targets: `make molecule-libvirt`, `make molecule-docker`.



Copyright and license
---------------------

Code is dual licensed under the [BSD 3 clause] (https://opensource.org/licenses/BSD-3-Clause) and the [MIT License] (http://opensource.org/licenses/MIT). Choose the one that suits you best.

Reach us:

Subscribe for roles updates at [FB] (https://www.facebook.com/SoftAsap/)

Join gitter discussion channel at [Gitter](https://gitter.im/softasap)

Discover other roles at  http://www.softasap.com/roles/registry_generated.html

visit our blog at http://www.softasap.com/blog/archive.html
