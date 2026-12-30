# SPDX-License-Identifier: Apache-2.0

include $(TOPDIR)/rules.mk

LUCI_TITLE:=LuCI support for per-device app and domain rate limit
LUCI_DESCRIPTION:=Web UI for domain-limit: limit or block selected apps and domains for selected devices (by MAC or IPv4), always, within time windows, after a time allowance or in steps.
LUCI_DEPENDS:=+luci-base +domain-limit
LUCI_PKGARCH:=all

PKG_VERSION:=2.4.0
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0
PKG_MAINTAINER:=Jianlong Chen
LUCI_MAINTAINER:=$(PKG_MAINTAINER)
LUCI_URL:=https://github.com/Jeremy0730/luci-app-domain-limit

define Package/luci-app-domain-limit/postinst
#!/bin/sh
if [ -z "$${IPKG_INSTROOT}" ]; then
	rm -rf /tmp/luci-indexcache /tmp/luci-indexcache.* /tmp/luci-modulecache
	if [ -x /etc/init.d/rpcd ]; then
		/etc/init.d/rpcd reload || true
	fi
fi
exit 0
endef

define Package/luci-app-domain-limit/prerm
#!/bin/sh
if [ -z "$${IPKG_INSTROOT}" ]; then
	rm -rf /tmp/luci-indexcache /tmp/luci-indexcache.* /tmp/luci-modulecache
fi
exit 0
endef

define Package/luci-app-domain-limit/postrm
#!/bin/sh
rm -rf /tmp/luci-indexcache /tmp/luci-indexcache.* /tmp/luci-modulecache
exit 0
endef

include $(TOPDIR)/feeds/luci/luci.mk

# call BuildPackage - OpenWrt buildroot signature
