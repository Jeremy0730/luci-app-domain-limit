# luci-app-domain-limit

[![English](https://img.shields.io/badge/English-current-blue)](README.md) [![简体中文](https://img.shields.io/badge/简体中文-点击切换-lightgrey)](README.zh-CN.md)

Per-device app/domain rate limit for OpenWrt. Cap Douyin or YouTube on one kid's phone without throttling the whole LAN. Match by MAC or IPv4; everything else is untouched.

Notes:
- OpenWrt / ImmortalWrt 23.05+ (fw4); 25.12 recommended. noarch.
- Target devices must use the router as DNS. Phone Private DNS and browser DoH bypass domain matching (redirect LAN port 53 if needed).
- Disable software/hardware flow offloading, Turbo ACC, NSS, etc., or traffic skips the limit.

This repository ships **two packages**:

| Package | What it is | Depends on |
| --- | --- | --- |
| **`domain-limit`** | Headless core: daemon, init script, UCI config, nftables/dnsmasq integration, app catalog, CLI | `firewall4`, `dnsmasq-full` (**no** `luci-base` / web stack) |
| **`luci-app-domain-limit`** | LuCI web UI only | `luci-base`, `domain-limit` |

Install only `domain-limit` on LuCI-free / pure-SSH firmware. Installing `luci-app-domain-limit` pulls in the core automatically (compatible with older single-package installs).

- **App presets**: pick Douyin, Kuaishou, Weibo, Xiaohongshu, Bilibili, iQIYI, Youku, TikTok, YouTube, Netflix, Instagram, Twitch, Steam, Windows Update or Apple software updates instead of typing domains; add extra domains as needed
- **Limit or block**: cap download/upload in Mbps, or drop the traffic entirely
- **Time windows**: apply a rule only on chosen weekdays between two times (windows may cross midnight, e.g. 22:00–07:00)
- **Allowance**: let a device use the apps freely for N minutes within each time window, then apply the limit or block; the count is cleared when the window ends (or at a configurable daily reset time, default midnight, for all-day rules)
- **Steps**: a ladder inside one rule, for example 4 Mbps after 30 minutes, 2 Mbps after 60, and block after 90. Do not add a second rule to stack another limit

## Repository layout

```
domain-limit/                 # headless core (Makefile + files/)
luci-app-domain-limit/        # LuCI UI (Makefile, htdocs/, root/, po/)
tools/                        # local ipk/apk packagers (no SDK)
  build_ipk.py                # builds .ipk (and calls build_apk.py)
  build_apk.py                # builds .apk
  common.py                   # shared package metadata / file collection
  pkg-scripts/                # control scripts for local packagers
    domain-limit/
    luci-app-domain-limit/
keys/                         # public keys for the GitHub Pages feed
.github/workflows/build.yml   # SDK release builds + Pages publish
```

## Installation

### Option 1: add the package feed (recommended)

**25.12 and later (apk)**

```sh
wget -O /etc/apk/keys/domain-limit.pem https://jeremy0730.github.io/luci-app-domain-limit/keys/domain-limit.pem
echo https://jeremy0730.github.io/luci-app-domain-limit/apk/packages.adb >> /etc/apk/repositories.d/customfeeds.list
apk update
apk add domain-limit                 # headless core only
# or:
apk add luci-app-domain-limit        # LuCI UI + core
```

**24.10 and earlier (opkg)**

```sh
wget -O /etc/opkg/keys/14ec4aa5138e7cfb https://jeremy0730.github.io/luci-app-domain-limit/keys/14ec4aa5138e7cfb
echo 'src/gz domain_limit https://jeremy0730.github.io/luci-app-domain-limit/ipk' >> /etc/opkg/customfeeds.conf
opkg update
opkg install domain-limit            # headless core only
# or:
opkg install luci-app-domain-limit   # LuCI UI + core
```

For the Simplified Chinese LuCI interface, also install `luci-i18n-domain-limit-zh-cn` (with the UI package).

After adding the feed you can also click "Update lists" in LuCI under System → Software and search for `domain-limit`.

### Option 2: manual install

Download the packages from [Releases](https://github.com/Jeremy0730/luci-app-domain-limit/releases) and install with System → Software → Upload Package, or:

```sh
# headless
apk add --allow-untrusted ./domain-limit-*.apk
opkg install ./domain-limit_*_all.ipk

# full web UI (installs/requires domain-limit)
apk add --allow-untrusted ./luci-app-domain-limit-*.apk
opkg install ./luci-app-domain-limit_*_all.ipk
```

## Usage (LuCI)

Menu: Services → Domain Rate Limit. Requires `luci-app-domain-limit`.

1. Turn on the main switch. Optionally set **Clear usage at** (default `00:00`). For example `06:00` keeps late-night use on the previous day's counter so a limit hit at 23:59 is not cleared one minute later.
2. Add a rule. On the **Rule** tab pick a device (MAC preferred), select apps and/or enter extra domains (`example.com` also matches all of its subdomains), then choose **Limit speed** with download/upload rates in Mbps, or **Block**.
3. On the **Limit** tab pick one mode. Right away applies a limit or block as soon as the rule is in effect. Free for a while allows normal use for the minutes you enter, then applies one action. Tighten in steps fills up to three stages in that same rule, for example 4 Mbps down and up after 30 minutes, 2 Mbps after 60, and block after 90. Set the hours if it should not apply all day. A device can have only one rule; edit the existing rule instead of adding a second one for the same MAC or address.
4. Save & Apply. The status section shows each rule's state (limiting, blocking, the current step rate, allowance left, outside time window), minutes used in the current window, collected IP addresses and dropped packets.

## Usage (UCI / SSH, no LuCI)

With only `domain-limit` installed, configure via UCI and the CLI.

Enable and set the daily usage reset time:

```sh
uci set domain-limit.global.enabled='1'
uci set domain-limit.global.reset_time='00:00'
```

Add a rule (example: limit YouTube on one MAC to 4 Mbps down/up, all day):

```sh
uci add domain-limit rule
uci set domain-limit.@rule[-1].enabled='1'
uci set domain-limit.@rule[-1].name='Living room TV'
uci set domain-limit.@rule[-1].device='aa:bb:cc:dd:ee:ff'
uci add_list domain-limit.@rule[-1].app='youtube'
uci set domain-limit.@rule[-1].policy='now'
uci set domain-limit.@rule[-1].action='limit'
uci set domain-limit.@rule[-1].dl_mbps='4'
uci set domain-limit.@rule[-1].ul_mbps='4'
uci set domain-limit.@rule[-1].schedule='always'
uci commit domain-limit
/etc/init.d/domain-limit enable
/etc/init.d/domain-limit restart
```

Useful commands:

```sh
domain-limit-status          # JSON status (same data the LuCI page shows)
domain-limit refresh         # refill nft sets / re-check tiers
domain-limit stop            # tear down nft/dnsmasq integration
uci show domain-limit        # dump config
```

App ids for `list app` match `/usr/share/domain-limit/apps.json` (for example `douyin`, `bilibili`, `youtube`, `netflix`, `steam`). Extra domains use `list domain 'example.com'`.

Notes:

- App domain lists are best effort. Apps change their domains and some use their own DNS (HTTPDNS) or hard-coded IPs, so a few requests may slip through. Add missing domains under Extra domains / `list domain`.
- Only minutes with real traffic (about 20 kbit/s or more) count towards the allowance. Usage is kept in RAM and starts from zero after a reboot.
- Steps and free minutes count only minutes with real traffic, and clear when the time window ends (or at the Clear usage at time when the rule is all day; default midnight). Traffic is unlimited before the first step. Each step has its own download and upload rate. At most 3 steps. Each device can have only one rule.
- Time windows use the router's time zone (System → System). A window that crosses midnight, e.g. 22:00–07:00, is one window, so its allowance is not cleared at midnight or at Clear usage at; it clears when that overnight window ends. For a whole-day window set the same start and end time.

- Limited devices must use the router as their DNS server. Private DNS on phones or secure DNS (DoH) in browsers bypasses domain matching. You can redirect LAN port 53 to the router in the firewall.
- Software/hardware flow offloading, Turbo ACC, NSS and similar acceleration must be off, otherwise traffic bypasses the limit.
- With an IPv4 address only IPv4 traffic is limited; with a MAC address both IPv4 and IPv6 are limited.

## How it works

- dnsmasq `nftset=` adds the addresses that the target domains resolve to into nftables sets; the daemon also resolves the domains itself every 10 minutes.
- In the fw4 forward chain, connections from the target device to addresses in the set get a conntrack mark (including connections opened before the rule took effect).
- Marked traffic is limited per direction with `limit rate over … drop` at the rate of the active step, or dropped on a block step. A named counter per rule measures usage.
- Every 30 seconds the daemon reads all counters with one nft call, checks each rule's time window and minutes used, and moves the conntrack mark into the matching step set (`dl_t0` and up). Steps change without reloading the firewall.

## Building

### With the OpenWrt / ImmortalWrt SDK

```sh
# in the SDK root
echo "src-git domain_limit https://github.com/Jeremy0730/luci-app-domain-limit.git" >> feeds.conf.default
./scripts/feeds update -a
./scripts/feeds install -a
make package/domain-limit/compile V=s
make package/luci-app-domain-limit/compile V=s
```

You can also copy the `domain-limit/` and `luci-app-domain-limit/` directories into `package/` (or the LuCI applications feed) and build them there.

### GitHub Actions

`.github/workflows/build.yml` builds apk (25.12) and ipk (24.10) packages for **both** `domain-limit` and `luci-app-domain-limit` with the ImmortalWrt SDK and generates a signed package index.

Pushing a `v*` tag (it must match `PKG_VERSION` in both Makefiles, e.g. `v2.4.0`):

1. uploads the packages to a GitHub Release;
2. publishes the package feed to GitHub Pages at `https://jeremy0730.github.io/luci-app-domain-limit/`.

Repository settings required:

- **Secrets and variables → Actions** (repository secrets):
  - `APK_PRIVATE_KEY`: private key for signing the apk index (ECDSA P-256 PEM)
  - `USIGN_KEY_BUILD`: private key for signing the opkg index (usign format)
- **Pages → Build and deployment → Source**: GitHub Actions

The matching public keys are in [`keys/`](keys/). If a private key is lost, generate a new pair, replace the file in `keys/`, and ask users to import the new public key.

### Quick local build (no SDK, no translations)

```sh
python tools/build_ipk.py   # writes dist/*.ipk and dist/*.apk for both packages
# or apk only:
python tools/build_apk.py
```

## License

[Apache-2.0](LICENSE)
