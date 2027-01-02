[app]
title = النظام المحاسبي تخليص
package.name = accont
package.domain = com.bashirjab
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,csv,json,db,xml,html
version = 0.1

requirements = python3,kivy==2.3.0,pyjnius,pillow,openpyxl,arabic-reshaper,python-bidi,plyer,fpdf2

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.enable_androidx = True
android.gradle_dependencies = androidx.core:core:1.12.0
# ✅ التعديل المهم: دعم 64 بت و 32 بت معاً
android.archs = arm64-v8a, armeabi-v7a
android.skip_update = True

p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
