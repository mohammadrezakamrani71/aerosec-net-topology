"""Generate hardened Cisco IOS configs from topology.json."""

from __future__ import annotations

import ipaddress
import json
from pathlib import Path


def _netmask(cidr: str) -> str:
    return str(ipaddress.ip_network(cidr, strict=False).netmask)


def generate_core_switch_config(data: dict, switch_idx: int) -> str:
    hostname = f"CORE-DIST-SW{switch_idx}"
    domain = data["domain"]
    syslog = data["syslog_server"]
    ntp = data["ntp_server"]

    lines = [
        f"hostname {hostname}",
        "!",
        "service password-encryption",
        "service timestamps log datetime msec",
        f"ip domain-name {domain}",
        "ip ssh version 2",
        "no ip http server",
        "!",
        "spanning-tree mode rapid-pvst",
        "spanning-tree portfast bpduguard default",
        "ip dhcp snooping",
        "!",
    ]

    for v in data["vlans"]:
        lines.extend([f"vlan {v['id']}", f" name {v['name']}", "!"])

    # SVI + HSRP per VLAN
    for v in data["vlans"]:
        ip = v["hsrp_sw1"] if switch_idx == 1 else v["hsrp_sw2"]
        pri = v["hsrp_pri_sw1"] if switch_idx == 1 else v["hsrp_pri_sw2"]
        mask = _netmask(v["subnet"])
        lines.extend(
            [
                f"interface Vlan{v['id']}",
                f" description {v['name']} Gateway",
                f" ip address {ip} {mask}",
                f" standby {v['id']} ip {v['gateway']}",
                f" standby {v['id']} priority {pri}",
                f" standby {v['id']} preempt",
            ]
        )
        if v["id"] == 20:
            lines.append(" ip access-group ISOLATE-ENG-OT in")
        lines.append(" no shutdown")
        lines.append("!")

    # Zero-trust segmentation ACL: block direct Corp IT <-> Engineering OT
    lines.extend(
        [
            "ip access-list extended ISOLATE-ENG-OT",
            " remark Deny direct lateral traffic from Engineering/OT to Corporate IT",
            " deny ip 10.20.20.0 0.0.0.255 10.20.10.0 0.0.0.255 log",
            " remark Allow Engineering/OT to Management Syslog/NTP only",
            f" permit udp 10.20.20.0 0.0.0.255 host {syslog} eq 514",
            f" permit udp 10.20.20.0 0.0.0.255 host {ntp} eq 123",
            " permit ip 10.20.20.0 0.0.0.255 10.20.30.0 0.0.0.63",
            " deny ip any any log",
            "!",
            f"logging host {syslog}",
            f"ntp server {ntp}",
            "banner motd # Authorized AeroSec Network Personnel Only. #",
            "!",
            "line vty 0 4",
            " login local",
            " transport input ssh",
            "!",
            "end",
            "",
        ]
    )
    return "\n".join(lines)


def generate_access_switch_config(data: dict, name: str, vlan_id: int, mgmt_ip: str) -> str:
    domain = data["domain"]
    syslog = data["syslog_server"]
    lines = [
        f"hostname {name}",
        "!",
        "service password-encryption",
        f"ip domain-name {domain}",
        "ip ssh version 2",
        "no ip http server",
        "!",
        "spanning-tree mode rapid-pvst",
        "ip dhcp snooping",
        f"ip dhcp snooping vlan {vlan_id}",
        f"ip arp inspection vlan {vlan_id}",
        "!",
        f"vlan {vlan_id}",
        "!",
        "interface GigabitEthernet0/1",
        " description Uplink to CORE-DIST-SW1",
        " switchport mode trunk",
        f" switchport trunk allowed vlan {vlan_id},99",
        " ip dhcp snooping trust",
        " ip arp inspection trust",
        "!",
        "interface GigabitEthernet0/2",
        " description Uplink to CORE-DIST-SW2",
        " switchport mode trunk",
        f" switchport trunk allowed vlan {vlan_id},99",
        " ip dhcp snooping trust",
        " ip arp inspection trust",
        "!",
        "interface range FastEthernet0/1 - 12",
        " switchport mode access",
        f" switchport access vlan {vlan_id}",
        " switchport port-security",
        " switchport port-security maximum 2",
        " switchport port-security violation restrict",
        " spanning-tree portfast",
        " spanning-tree bpduguard enable",
        "!",
        "interface Vlan99",
        f" ip address {mgmt_ip} 255.255.255.240",
        " no shutdown",
        "!",
        "ip default-gateway 10.20.99.1",
        f"logging host {syslog}",
        "banner motd # Authorized AeroSec Network Personnel Only. #",
        "!",
        "line vty 0 4",
        " login local",
        " transport input ssh",
        "!",
        "end",
        "",
    ]
    return "\n".join(lines)


def build_all(topology_path: Path, out_dir: Path) -> list[Path]:
    data = json.loads(topology_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "CORE-DIST-SW1.cfg": generate_core_switch_config(data, 1),
        "CORE-DIST-SW2.cfg": generate_core_switch_config(data, 2),
        "ACCESS-CORP-SW1.cfg": generate_access_switch_config(data, "ACCESS-CORP-SW1", 10, "10.20.99.4"),
        "ACCESS-ENG-OT-SW2.cfg": generate_access_switch_config(data, "ACCESS-ENG-OT-SW2", 20, "10.20.99.5"),
    }
    written: list[Path] = []
    for fname, content in outputs.items():
        p = out_dir / fname
        p.write_text(content, encoding="utf-8")
        written.append(p)
    return written


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    files = build_all(root / "topology.json", root / "configs")
    print(f"Generated {len(files)} Cisco IOS configs in {root / 'configs'}")
