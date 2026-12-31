import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


def test_alertmanager_binary(host):
    f = host.file('/opt/prometheus_alertmanager/alertmanager/alertmanager')

    assert f.exists
    assert f.user == 'root'


def test_service_running_and_enabled(host):
    assert not host.ansible(
            "service",
            "name=prometheus-alertmanager enabled=true state=started")['changed']


def test_service_listens_on_ports(host):
    assert host.socket("tcp://0.0.0.0:9093").is_listening
