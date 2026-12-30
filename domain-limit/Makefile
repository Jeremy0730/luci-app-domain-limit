# SPDX-License-Identifier: Apache-2.0

include $(TOPDIR)/rules.mk

PKG_NAME:=domain-limit
PKG_VERSION:=2.4.0
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0
PKG_MAINTAINER:=Jianlong Chen <jianlongchen@foxmail.com>

include $(INCLUDE_DIR)/package.mk

define Package/domain-limit
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Per-device app and domain rate limit
  URL:=https://github.com/Jeremy0730/luci-app-domain-limit
  DEPENDS:=+firewall4 +dnsmasq-full
  PKGARCH:=all
endef

define Package/domain-limit/description
  Limit or block selected apps and domains for selected devices
  (by MAC or IPv4), always, within time windows, after a time
  allowance or in steps. Uses fw4/nftables and dnsmasq nftset.
  Works standalone via UCI without LuCI.
endef

define Package/domain-limit/conffiles
/etc/config/domain-limit
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
endef

define Build/Configure
endef

define Build/Compile
endef

define Package/domain-limit/install
	$(INSTALL_DIR) $(1)/etc/config
	$(INSTALL_CONF) ./files/etc/config/domain-limit $(1)/etc/config/domain-limit
	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/etc/init.d/domain-limit $(1)/etc/init.d/domain-limit
	$(INSTALL_DIR) $(1)/etc/hotplug.d/iface
	$(INSTALL_BIN) ./files/etc/hotplug.d/iface/99-domain-limit $(1)/etc/hotplug.d/iface/99-domain-limit
	$(INSTALL_DIR) $(1)/usr/sbin
	$(INSTALL_BIN) ./files/usr/sbin/domain-limit $(1)/usr/sbin/domain-limit
	$(INSTALL_BIN) ./files/usr/sbin/domain-limit-status $(1)/usr/sbin/domain-limit-status
	$(INSTALL_DIR) $(1)/usr/share/domain-limit
	$(INSTALL_DATA) ./files/usr/share/domain-limit/apps.json $(1)/usr/share/domain-limit/apps.json
endef

define Package/domain-limit/postinst
#!/bin/sh
if [ -z "$${IPKG_INSTROOT}" ]; then
	/etc/init.d/domain-limit enable
	/etc/init.d/domain-limit start || true
fi
exit 0
endef

define Package/domain-limit/prerm
#!/bin/sh
if [ -z "$${IPKG_INSTROOT}" ]; then
	if [ -x /etc/init.d/domain-limit ]; then
		/etc/init.d/domain-limit stop || true
		/etc/init.d/domain-limit disable || true
	fi
fi
exit 0
endef

$(eval $(call BuildPackage,domain-limit))
