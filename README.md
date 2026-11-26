# AeroSec-Net-Topology — Enterprise & Aerospace-Grade Segmented Network Design

**AeroSec-Net-Topology** is a reference enterprise network architecture and automated Cisco IOS configuration generator built around **High Availability (HSRP)**, **Zero-Trust VLAN Segmentation (IT vs. Engineering/OT)**, and **Layer 2/3 Security Hardening**.

![Network Architecture](docs/architecture.svg)

## Architecture Highlights

- **Redundant Core/Distribution Layer:** Dual Layer-3 switches (`CORE-DIST-SW1`, `CORE-DIST-SW2`) running **Rapid-PVST+** and **HSRP** with load-balanced active gateways across VLANs.
- **Strict IT / Engineering-OT Isolation:** Extended ACL (`ISOLATE-ENG-OT`) prevents lateral movement between Corporate IT (`VLAN 10`) and Engineering/OT (`VLAN 20`) while allowing controlled Syslog/NTP and DMZ access.
- **Layer 2 Defense-in-Depth:** Enforces **DHCP Snooping**, **Dynamic ARP Inspection (DAI)**, **Port Security**, and **BPDU Guard** on all access switchports.
- **Automated Config Generation (`generator/build_configs.py`):** Zero-dependency Python script that compiles `topology.json` into hardened Cisco IOS configurations in `configs/`.

## IP Addressing & VLAN Plan (VLSM)

| VLAN ID | Name | Subnet (CIDR) | Virtual Gateway (HSRP) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `10` | `CORP_IT` | `10.20.10.0/24` | `10.20.10.1` | Corporate workstations & office IT |
| `20` | `ENG_OT_ISOLATED` | `10.20.20.0/24` | `10.20.20.1` | Isolated engineering & lab systems |
| `30` | `DMZ_SERVICES` | `10.20.30.0/26` | `10.20.30.1` | Public/semi-trusted services |
| `99` | `MGMT_NET` | `10.20.99.0/28` | `10.20.99.1` | Out-of-band SSHv2, Syslog & NTP management |

## Quick Start

Generate all Cisco IOS configurations from `topology.json`:

```bash
python3 generator/build_configs.py
```

Run unit tests:

```bash
python3 -m unittest discover -s tests -v
```

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
