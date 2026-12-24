[app]
title = Nexo
package.name = nexo
package.domain = org.nexo
source.dir = .
source.include_exts = py,png
version = 1.0
icon.filename = nexo.png
requirements = python3,pygame,pyjnius,pillow,certifi
p4a.bootstrap = sdl2
orientation = landscape
fullscreen = 1
android.permissions = INTERNET,QUERY_ALL_PACKAGES
android.api = 34
android.minapi = 26
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
