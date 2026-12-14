[app]
title = IPTV Checker Pro
package.name = iptvcheckerpro
package.domain = org.aboughita
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt
version = 2.1.0
requirements = python3,kivy,requests
orientation = portrait
fullscreen = 0

# Android permissions needed for HTTP/HTTPS server checks.
android.permissions = INTERNET, ACCESS_NETWORK_STATE
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
