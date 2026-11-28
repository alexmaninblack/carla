<!-- SPDX-FileCopyrightText: 2026 EPAM Systems, Inc. -->
<!-- SPDX-License-Identifier: MIT -->

# Demo stand wired internet setup

Research date 13 November 2026. The plan assumes the USG is the compact
three-port model with `WAN 1` and `LAN 1`. The venue uplink, the stand's current
IP addresses, and the devices' running configurations need on-site confirmation.

## Cut over the lab stand to the provisioned USG

The USG is already adopted by UniFi Network 10.6 on the M4. Start at the M4's
local console with the M4 directly connected to `USG LAN 1`, Ethernet on DHCP,
and `WAN 1` disconnected. The M1 is retired.

| Device | Ethernet setting |
| --- | --- |
| Working Mac | `192.168.247.1/24` manually assigned |
| Raspberry Pi | `192.168.247.3/24` manually assigned |
| Jetson Orin Nano | `192.168.247.5/24` manually assigned and verified after NFS boot on 21 November 2026 |
| M4 with UniFi Network | Restore `192.168.247.4/24` after changing the USG LAN |
| USG `LAN 1` | Proposed `192.168.247.254/24`. Confirm the address is free. |
| Flex Mini and DHCP clients | DHCP from the USG. Proposed pool `192.168.247.100` through `192.168.247.149`, subject to checking existing static addresses. |

1. On the M4, open `https://localhost:8443` and confirm the USG is **Online**.
   Record the M4's current Ethernet address and the existing LAN settings. If
   Device SSH Authentication is already enabled, make sure you can retrieve the
   configured USG credentials from **UniFi Devices → Device Updates and Settings
   → Device SSH Settings** for recovery. Check that the upstream subnet and
   mask leave `192.168.247.0/24` available for the stand LAN.
   [Ubiquiti device SSH settings](https://help.ui.com/hc/en-us/articles/204909374-Connecting-to-UniFi-with-Debug-Tools-SSH).
2. In **Settings → Networks**, edit the existing **Default** LAN. Set
   **Gateway IP/Subnet** to `192.168.247.254/24`, leave the DHCP server enabled,
   and set the verified DHCP pool. Apply while the M4 is still connected directly
   to `LAN 1`. If the M4 keeps its old `192.168.1.x` address, renew its DHCP lease.
   Confirm the M4 receives `192.168.247.x` and can reach `192.168.247.254` before
   changing its Ethernet settings again. If DHCP still gives it `192.168.1.x`,
   check the USG provisioning status in UniFi before proceeding.
   [Changing a UniFi LAN subnet](https://help.ui.com/hc/en-us/articles/16602606163991-Changing-a-Virtual-Network-Subnet).
   If saving Default reports `The configuration overlaps with the WAN IP`,
   check the address and mask under **Settings → Internet** for WAN 1 and any
   configured WAN 2. A configured static WAN address can conflict with the LAN
   even with the WAN cable disconnected. Use the WAN settings assigned by the
   upstream administrator. If the actual upstream subnet includes
   `192.168.247.0/24` or part of it, an upstream handoff on a different subnet
   preserves the stand's fixed addresses. An unused DHCP pool or a different
   LAN gateway address within the same `/24` cannot resolve that overlap.
   On 13 November 2026, Safari Web Inspector showed `api.err.WanIpOverlapped`
   with `subnet: 0.0.0.0/0` while both WAN ports were disconnected. That value
   covers all IPv4 networks. The screenshot also showed Auto-Scale Network
   generating a pool through `.254`, the proposed gateway address. Disable
   Auto-Scale Network, select Manual for the DHCP settings, and retry with
   the verified `.100–.149` pool and automatic DHCP DNS and default gateway.
   If the same error persists, test with a known DHCP uplink on WAN 1 whose
   subnet overlaps neither the current `192.168.1.0/24` nor the intended
   `192.168.247.0/24`. Once the USG shows a WAN lease, retry the LAN change
   from the directly connected M4. If the error still reports `0.0.0.0/0`,
   capture the response under Safari Web Inspector **Network → Preview**
   for controller troubleshooting. A similar report on USG-Pro-4 and
   Network 10.0.162 identified the unused second WAN in that setup. This
   stand's response does not identify a WAN port.
   [UniFi DHCP server defaults](https://help.ui.com/hc/en-us/articles/360012097513-UniFi-DHCP-Server),
   [Safari Network tools](https://webkit.org/web-inspector/network-tab/),
   [Related USG-Pro-4 report](https://community.ui.com/questions/e060de95-f3a9-4690-9bf2-648f50423266).
3. On the M4, open **System Settings → Network → Ethernet → Details → TCP/IP**
   and set IPv4 to **Manually**. Enter `192.168.247.4`, mask `255.255.255.0`,
   and router `192.168.247.254` if the M4 should use wired internet. For wired
   internet, set DNS to `192.168.247.254` if the USG answers DNS queries, or use
   the DNS server assigned for the uplink. The UniFi UI is still at
   `https://localhost:8443` on the M4. In UniFi, search settings for **Override
   Inform Host** and set the host to `192.168.247.4` so devices get a stable
   controller address. Confirm the USG returns to **Online** before adding the
   switch. If the gateway responds locally at `.254` but is still **Offline**,
   connect to it from the M4 using the provisioned device SSH credentials and
   run `set-inform http://192.168.247.4:8080/inform` on the USG. If the USG shell
   does not recognize `set-inform`, enter `mca-cli` first. This updates the
   address of the existing controller after the M4's IP changes.
   [Mac TCP/IP settings](https://support.apple.com/en-gu/guide/mac-help/mh14129/mac),
   [UniFi Inform Host setting](https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi),
   [UniFi manual inform](https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3).
4. Power the Flex Mini over USB-C. Move the M4 cable from `USG LAN 1` to a Flex
   Mini client port. Run a new cable from `USG LAN 1` to Flex Mini port 1. If
   there is an old uplink to the Flex Mini, remove it before connecting the USG.
   Connect the working Mac and Pi to other Flex Mini ports. In **UniFi Devices**,
   adopt the Flex Mini when it shows **Pending Adoption**. If it shows **Managed
   by Other**, reset only the Flex Mini after confirming its old port settings
   can be discarded, then adopt it. Keep the switch ports on the Default LAN.
   [Flex Mini quick-start guide](https://dl.ui.com/qsg/USW-Flex-Mini/USW-Flex-Mini_EN.html),
   [UniFi device adoption](https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption).
5. From the working Mac, check the Pi at `192.168.247.3` and M4 at
   `192.168.247.4` over Ethernet. Confirm both UniFi devices are **Online**.
   Connect the upstream Ethernet cable to `USG WAN 1`, using DHCP on WAN if
   the upstream provides it. Check the WAN lease and test DNS and HTTPS from
   the M4 over Ethernet. To use the USG for internet on the working Mac or Pi,
   keep their fixed IPs and add gateway `192.168.247.254` and working DNS on
   those devices. Local-only endpoints can keep their existing gateway and
   DNS configuration.

If the switch cutover interrupts the demo, disconnect the USG from the Flex
Mini and reconnect the stand devices to their previous switch ports. The fixed
IPs on the working Mac and Pi allow their local traffic to resume independently
of the USG. Reconnect the M4 directly to `USG LAN 1` to continue troubleshooting.

## Choose the uplink

| What the stand has | How to connect it |
| --- | --- |
| An existing router with a free LAN port, or an approved venue Ethernet jack that supplies DHCP and allows several devices | Connect the router LAN or venue jack to the Flex Mini. The upstream router supplies client IP addresses, DNS, and internet access. This is the first setup to try if sharing the upstream network is acceptable. |
| An approved Ethernet uplink and a requirement for a separate, reusable stand subnet | Connect the uplink to a supported router's WAN port and the router's LAN port to the Flex Mini. The stand keeps its own LAN addresses when the WAN changes. The existing USG is suitable for a bench test behind an existing router. |
| An ISP modem or fiber ONT handing off a bridged Ethernet connection | Put a supported router between the modem or ONT and the Flex Mini. Get the required WAN settings from the provider, including DHCP, PPPoE or static IP, and any VLAN tag. |
| Venue Wi-Fi only | Use a venue-approved Wi-Fi client router with a LAN port, or use macOS Internet Sharing from Wi-Fi to a dedicated Ethernet adapter for a bench test. Feed the Flex Mini from that LAN port or adapter. |
| Cellular data with a physical SIM | Connect the cellular router's Ethernet LAN to `USG WAN 1`. Use DHCP on the USG WAN and keep the two LAN subnets distinct. See [cellular uplink for the SCSK demo](#cellular-uplink-for-the-scsk-demo). |

The Flex Mini is a five-port gigabit Layer 2 switch. One uplink leaves four
ports for stand devices. Power it with its 5 V USB-C adapter, or use compatible
PoE into port 1. With USB-C power, port 1 is a convenient uplink for labeling.
For an untagged LAN, the switch just forwards Ethernet. If it already has a
managed configuration, check that the uplink and client ports are active on
the same untagged network. [Flex Mini specifications](https://techspecs.ui.com/unifi/switching/usw-flex-mini),
[Flex Mini installation guide](https://dl.ui.com/qsg/USW-Flex-Mini/USW-Flex-Mini_EN.html),
[UniFi switch port settings](https://help.ui.com/hc/en-us/articles/33402927617047-UniFi-Switch-Settings).

If the venue uses 802.1X, a sign-in portal, or registered MAC addresses, confirm
that its network team permits the intended topology and ask for the required
handoff settings. A working laptop connection proves access for that laptop.
Confirm that the jack also permits the switch and multiple clients, or that the
venue supports and authorizes a router on its port.
[UniFi wired 802.1X authentication](https://help.ui.com/hc/en-us/articles/115004589707-MAC-Based-VLAN-Assignment-Using-802-1x-in-UniFi-Network).

For the Mac bench option, open **System Settings → General → Sharing → Internet
Sharing**. Choose Wi-Fi as the source and the Ethernet adapter as the destination.
Cable that adapter to the Flex Mini and leave the Mac awake for the test.
[Apple Internet Sharing guide](https://support.apple.com/en-ie/guide/mac-help/mchlp1540/27/mac/27).

## Venue Wi-Fi uplink with GL.iNet Opal

Documentation checked on 19 November 2026. The GL-SFT1200 can join the
venue Wi-Fi through its Repeater feature and supply Ethernet to USG `WAN 1`.
Before travelling, set its administrator password and a recognizable local
Wi-Fi name, and test the configuration with an available Wi-Fi network.
The local admin page works before the upstream internet connection is ready.
[Opal setup guide](https://docs.gl-inet.com/router/en/4/user_guide/gl-sft1200/).

At the venue, power the Opal and connect a phone to its own Wi-Fi. Open
`http://192.168.8.1`, select **INTERNET → Repeater → Connect**, choose the
venue SSID, and enter the venue Wi-Fi password. Complete any guest login
page on that phone while it remains connected to the Opal. Firmware v4.6+
includes Public Hotspot Login Mode to help open such portals.
[Repeater setup](https://docs.gl-inet.com/router/en/4/interface_guide/internet_repeater/) ·
[Guest portal login](https://docs.gl-inet.com/router/en/4/faq/connect_to_a_hotspot_with_captive_portal/).

Connect `Opal LAN → USG WAN 1`, with DHCP on the USG WAN. Check that the
Opal's `192.168.8.0/24`, the venue subnet, and the stand LAN are distinct,
then verify the actual demo from a wired client. For enterprise Wi-Fi,
check the site's EAP requirements and the installed firmware. GL.iNet
documents Opal EAP support starting with v4.8.
[EAP support](https://docs.gl-inet.com/router/en/4/tutorials/eap/).

### Phone hotspot through Opal, USG and Flex Mini

The documented interfaces support the following topology. This is a
configuration review. A physical end-to-end test is still required.

```text
Phone cellular connection
  → Phone Wi-Fi hotspot
    → Opal Repeater (default WISP routing)
      Opal LAN 192.168.8.1/24, DHCP server
      → USG WAN 1 (DHCP client, receives 192.168.8.x)
        USG LAN 1 (stand gateway, proposed 192.168.247.254/24)
        → Flex Mini
          → Working Mac, Pi and M4 (192.168.247.x/24)
```

Use the Opal LAN port for the cable to USG `WAN 1`. Connect USG `LAN 1`
to the Flex Mini with the stand ports in the same intended LAN. Both
routers can supply DHCP on their respective LANs. Check that the phone
hotspot, Opal LAN and USG LAN subnets are distinct. Confirm the actual
USG LAN address before using the proposed `.254` gateway on clients.
[GL.iNet Repeater routing](https://docs.gl-inet.com/router/en/4/interface_guide/internet_repeater/) ·
[USG port roles](https://dl.ui.com/qsg/USG/USG_EN.html).

On each manually addressed stand device needing internet, configure the
actual USG LAN address as its default gateway and a working DNS server.
Test the USG DNS forwarder before using its address for DNS. This topology
adds address translation at the USG, Opal and phone, with possible carrier
NAT as well. It is suitable in principle for outbound internet connections.
Public inbound access requires separate verification.
[USG address translation](https://help.ui.com/hc/en-us/articles/115005779887-Intro-to-Networking-Network-Address-Translation-NAT-and-the-Internet) ·
[Upstream NAT and inbound access](https://help.ui.com/hc/en-us/articles/235723207-UniFi-Gateway-Port-Forwarding).

Qualify the setup from the wired stand with client Wi-Fi disabled. Check
local communication between the working Mac, Pi and M4, DNS and HTTPS,
then the actual AosCloud connection and demo update flow. Repeat after a
network restart. Configure the Opal initially from a wired laptop or a
second phone while the primary phone provides its hotspot.

## Cellular uplink for the SCSK demo

Retail listings checked on 18 November 2026 for the 24 November demo. Tokyo
was the reference area for pickup and delivery. Check the delivery date or
pickup status for the chosen address or branch before ordering.

| Device | Listed price with tax | Purchase and connection details |
| --- | --- | --- |
| **TP-Link Archer MR600 (JP)** | **¥22,880** | First choice for outbound internet. The SIM-free LTE router takes a nano-SIM and has dedicated gigabit LAN ports. Yodobashi showed low online stock, stock in 21 stores and estimated delivery to Shinjuku by 19 November. [TP-Link Japan specifications](https://www.tp-link.com/jp/press/news/21226/) · [Yodobashi listing](https://www.yodobashi.com/product/100000001008570469/) · [Branch stock](https://www.yodobashi.com/ec/product/stock/100000001008570469/). |
| I-O DATA UD-LTA | ¥18,800 | Lower-cost LTE option. It takes a nano-SIM and its RJ45 port defaults to LAN. Joshin listed stock at its online member price. Confirm the arrival date for the delivery address. [I-O DATA specifications](https://www.iodata.jp/product/tsushin/m2m/ud-lta/spec.htm) · [Joshin listing](https://joshinweb.jp/peripheral/16542/4957180181646.html). |
| TP-Link Deco X50-5G | ¥49,800 | 5G option with three built-in Ethernet ports. Check operator bands and coverage at the stand, including LTE fallback. Yodobashi listed low online stock and pickup at eligible stores. [TP-Link Japan specifications](https://www.tp-link.com/jp/home-networking/deco/deco-x50-5g/) · [Yodobashi listing](https://www.yodobashi.com/product/100000001007890924/). |

If the lab needs a SIM, the DHA Nippon SIM `DHA-SIM-300` is a ¥2,980 prepaid
physical SIM with 10 GB over 30 days on the NTT Docomo network. DHA lists
support for unlocked routers and LTE bands that overlap the Japanese MR600,
including bands 1, 3, 19 and 28. Bic Camera's stock list showed availability
in Shinjuku and Akihabara. Budget ¥25,860 for the MR600 and SIM. The pairing
and reception still need an on-site test.
[DHA SIM specifications](https://www.nipponsim.jp/products/dha-sim-300) ·
[Bic Camera listing](https://www.biccamera.com/bc/item/13028070/) ·
[Bic Camera branch stock](https://www.biccamera.com/bc/tenpo/SfrBcToriokiList.jsp?GOODS_NO=13028070).

DHA's recharge service, checked on 19 November, lists `DHA-SIM-300`.
Enter the SIM's ICCID at the recharge page to see its balance, expiry,
eligible replacement plans and prices. Purchased plans wait in standby
and activate when the current plan expires or its balance reaches 0.5 GB.
Current product specifications state that remaining data carries over.
Without a replacement plan, exhausted high-speed data falls back to up to
128 kbps until the current plan expires. Purchase recharge by 17:59 on
the expiry date and complete payment by 19:00. An expired line requires
a new SIM. Save the ICCID before installing the SIM in the router.
[DHA recharge and FAQ](https://dhamobile.jp/data/) ·
[Current SIM specifications](https://store.dhamobile.jp/products/dha-sim-300-320-302).

For same-store pickup, on 18 November Yodobashi Multimedia Kinshicho
showed the MR600 in limited stock and the DHA-SIM-300 in stock, with both
listed as ready within 30 minutes of ordering for pickup. The pickup desk
is on the first floor of Termina at JR Kinshicho Station's south exit.
[MR600 branch stock](https://www.yodobashi.com/ec/product/stock/100000001008570469/) ·
[DHA-SIM-300 branch stock](https://www.yodobashi.com/ec/product/stock/100000001008527624/) ·
[Kinshicho store](https://www.yodobashi.com/ec/store/en/0023/).

On 18 November, both Yodobashi product pages showed free delivery by
Thursday, 19 November for Marunouchi, Chiyoda (`100-0005`). To meet the
Friday noon deadline, check that the cart still quotes Thursday for both
items or offers Friday `午前中` (morning) for both before paying.
[MR600](https://www.yodobashi.com/product/100000001008570469/) ·
[DHA-SIM-300](https://www.yodobashi.com/product/100000001008527624/) ·
[Delivery scheduling](https://www.yodobashi.com/ec/support/beginner/delivery/option/).

1. Insert the nano-SIM into the MR600 and enable its 4G router mode. If the
   DHA SIM needs a manual profile, enter `m-air.jp` as the APN, leave username
   and password blank and select CHAP per DHA. Connect a laptop to a dedicated
   MR600 LAN port and test internet access with Wi-Fi off.
   [TP-Link MR600 APN setup](https://www.tp-link.com/jp/support/faq/3750/) ·
   [DHA APN settings by SKU](https://www.nipponsim.jp/%E8%A4%87%E8%A3%BD-sim%E8%A8%AD%E5%AE%9A%E6%96%B9%E6%B3%95).
2. Before connecting the USG, check its current LAN subnet. The MR600 and a
   factory-default USG both use `192.168.1.1` on their LANs. If the USG still
   uses `192.168.1.0/24`, change the MR600 LAN to an unused subnet such as
   `192.168.10.0/24` first. The planned stand subnet `192.168.247.0/24` is
   distinct from the MR600 default. The UD-LTA defaults to `192.168.10.1/24`.
   [MR600 quick-start guide](https://static.tp-link.com/upload/manual/2025/202503/20250310/7106510689_Archer%20MR600_QIG%28JP%29_V1.0.0.pdf) ·
   [USG quick-start guide](https://dl.ui.com/qsg/USG/USG_EN.html) ·
   [UD-LTA LAN settings](https://www.iodata.jp/lib/manual/ud-lta/setscreen/detail/nw/lan.html).
3. Connect `MR600 LAN → USG WAN 1` over Ethernet with DHCP on `WAN 1`.
   Confirm a WAN lease in UniFi and run the SCSK demo from a wired stand
   client with Wi-Fi off. Repeat after restarting the cellular router at the
   demo location. This setup uses two layers of NAT for outbound internet.

### Ubiquiti cellular options

The Japanese Ubiquiti store did not list the cellular models below when
checked on 18 November 2026. Local stock and a Japan-certified version
could not be verified for delivery by the SCSK demo. Sonet, an authorized
Japanese Ubiquiti distributor, lists Teltonika for cellular uplinks to UniFi.
[Ubiquiti Japan catalogue](https://jp.store.ui.com/jp/ja/category/all-integrations) ·
[Sonet cellular products](https://sonet.co.jp/teltonika/mobilerouter).

- **Mobile Router Ultra (`UMR-Ultra`)** is the closest Ubiquiti match for a
  standalone LTE uplink. It takes a nano-SIM, connects to USG `WAN 1` over
  Ethernet, and can hand off its cellular address in LTE passthrough mode.
  The UMR has its own management interface.
  [Ubiquiti UMR specifications](https://techspecs.ui.com/unifi/integrations/umr-ultra-us) ·
  [UMR network modes](https://help.ui.com/hc/en-us/articles/31173602814103-UniFi-Mobile-Router-Network-Modes).
- **UniFi 5G Max and 5G Backup** support primary WAN over Ethernet with
  PoE power and adoption into UniFi Network. Primary-WAN support on the
  legacy USG-3P could not be confirmed in Ubiquiti's documentation.
  [UniFi cellular WAN setup](https://help.ui.com/hc/en-us/articles/29887153953559-UniFi-5G-and-LTE-Backup-Best-Practices) ·
  [USG lifecycle status](https://help.ui.com/hc/en-us/articles/1500001268521-Ubiquiti-s-Vintage-and-Legacy-Products).
- **UniFi LTE Backup and LTE Backup Pro** provide failover via the LAN.
  Ubiquiti's original U-LTE guide lists the USG for this purpose and the US
  product uses AT&T. For the demo's primary WAN, use the MR600 (JP).
  [U-LTE installation guide](https://dl.ui.com/qsg/U-LTE/U-LTE_EN.html) ·
  [U-LTE datasheet](https://dl.ui.com/ds/u-lte_ds.pdf).

## Start with the Flex Mini and an existing router

```text
Existing router LAN or approved venue jack
  → Flex Mini port 1 (USB-C power)
    → Port 2: test laptop
    → Ports 3–5: other stand devices
```

1. Test the uplink with a laptop wired directly to it. Turn off the laptop's
   Wi-Fi and set the Ethernet adapter to DHCP. Record the IP address and subnet,
   default gateway, and DNS servers, then open an HTTPS site. Use this as the
   baseline for the switch test.
2. Move the uplink to port 1 and plug the laptop into port 2. Renew its DHCP
   lease, confirm the same subnet and gateway, and repeat the HTTPS test.
3. Plug in a second authorized device. Confirm both devices have distinct IP
   addresses and internet access at the same time. Then connect the remaining
   stand devices and verify their normal demo traffic.

## Bench-test the USG if the stand needs its own subnet

```text
Existing router LAN (example 192.168.1.0/24)
  → USG WAN 1 (DHCP client)
    USG LAN 1 (example 192.168.50.1/24, DHCP server)
    → Flex Mini port 1 (USB-C power)
      → Ports 2–5: wired stand devices
```

Ubiquiti classifies the USG as Legacy. **UniFi Network 10.6 is the last release
series with USG support. UniFi Network 11 removes it.** For a managed bench test,
use a compatible UniFi Network host on the stand LAN. If the current installation
is already on 11, use a separate 10.6 test instance. Check the USG firmware and
apply Ubiquiti's 4.4.57 security update if the unit is on 4.4.56 or older. For a
permanent stand that needs its own gateway, use a supported router.
[Ubiquiti legacy product list](https://help.ui.com/hc/en-us/articles/1500001268521-Ubiquiti-s-Vintage-and-Legacy-Products),
[UniFi Network 11 release notes](https://community.ui.com/releases/UniFi-Network-Application-11-0-97/15662d06-8122-44e2-a1ba-af5d71b8a045),
[USG firmware advisory](https://community.ui.com/releases/Security-Advisory-Bulletin-028-028/696e4e3b-718c-4da4-9a21-965a85633b5f).

For a basic test with a factory-default USG on the updated firmware, try the
default configuration first if the upstream router uses DHCP and its subnet
does not overlap `192.168.1.0/24`. Use the wiring above with the default USG
LAN address `192.168.1.1`, then check DHCP and HTTPS from a wired client. Use
UniFi Network to provision a different LAN subnet or manage the setup.
[USG port defaults](https://dl.ui.com/qsg/USG/USG_EN.html).

1. Use the USG's 12 V power adapter. With its WAN unplugged, connect a DHCP-enabled
   laptop to `LAN 1`. A factory-default USG serves `192.168.1.0/24` with gateway
   `192.168.1.1`. If the unit was adopted previously, use its existing management
   setup and preserve any configuration you need before resetting it.
   [USG quick-start guide](https://dl.ubnt.com/guides/UniFi/USG_QSG.pdf).
2. Adopt or open the USG in the compatible UniFi Network application from the LAN
   side. Configure the stand LAN and leave DHCP enabled there. Preserve the
   current stand subnet if the demo depends on fixed IP addresses and it has no
   overlap with the uplink. Otherwise, `192.168.50.0/24` is an example, with
   gateway `192.168.50.1` and a DHCP pool of `192.168.50.100–192.168.50.199`.
   Check the full subnet mask on the uplink before choosing a range. Renew the
   laptop's lease after applying the change.
   [UniFi device adoption](https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption),
   [Changing a UniFi network subnet](https://help.ui.com/hc/en-us/articles/16602606163991-Changing-a-Virtual-Network-Subnet).
3. Connect the upstream router's LAN to `WAN 1` and leave the USG WAN on DHCP
   unless the upstream administrator specifies otherwise. Connect `LAN 1` to
   the Flex Mini. Use this as the switch's only uplink. Check that the USG gets
   a WAN address and that the laptop gets a stand LAN address, gateway, and DNS
   settings. Keep a single DHCP server on the stand LAN. Give devices that need
   stable addresses a DHCP reservation, or document static addresses outside
   the DHCP pool and configure their gateway and DNS.
   [USG port defaults](https://dl.ui.com/qsg/USG/USG_EN.html),
   [UniFi DHCP server](https://help.ui.com/hc/en-us/articles/360012097513-UniFi-DHCP-Server),
   [UniFi DHCP reservations](https://help.ui.com/hc/en-us/articles/15179064940439-UniFi-DNS-Records-and-Local-Hostnames).
4. If both routers translate addresses, the result is double NAT. Ordinary
   outbound web and update traffic can still work. Keep port forwarding off for
   this outbound-only setup. If stand devices must be blocked from reaching the
   upstream LAN, enforce that with gateway firewall rules and test it explicitly.
   [UniFi double NAT documentation](https://help.ui.com/hc/en-us/articles/235723207-UniFi-Gateway-Port-Forwarding),
   [UniFi firewall rule directions](https://help.ui.com/hc/en-us/articles/27699646208279-UniFi-Gateway-Advanced-Firewall-Rules).

## Verify before the demo

| Check | Expected result or next step |
| --- | --- |
| Ethernet link | The Flex Mini port LED shows a link. If dark, check power, cable, and the upstream port. |
| Ethernet IP, gateway, and DNS | The address matches the intended LAN, and a default gateway and DNS servers are present. A self-assigned `169.254.x.x` address calls for a DHCP, cabling, port-profile, or venue authorization check. |
| DNS and HTTPS with Wi-Fi off | `nslookup example.com` resolves and `curl -I --max-time 10 https://example.com` returns an HTTP response. If a sign-in page appears, confirm the uplink requirements with the venue. Then test the real demo's internet endpoints. |
| A second wired client | Both devices can get online simultaneously. If the direct laptop test passed but this fails, check the venue's per-port client policy and the Flex Mini port settings. |
| Local demo and restart | Run the actual demo between its wired devices, then verify internet and local demo traffic again after restarting the stand network equipment. If the demo should run offline, disconnect only the WAN uplink and repeat the local demo test. |

For the initial cutover, record the original cable layout and any fixed device
addresses. If the test fails, restore that layout and the original client IP
settings. Before choosing the final topology, record the uplink type, whether
multiple wired clients are allowed, and which stand devices require fixed IPs.
