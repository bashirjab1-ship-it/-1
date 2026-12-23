[app]
title = النظام المحاسبي تخليص
package.name = hssystem
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,csv,json,db,xml
version = 0.1

requirements = python3==3.10.12,hostpython3==3.10.12,kivy==2.3.0,openpyxl,arabic-reshaper,python-bidi==0.4.2,plyer,reportlab,Pillow

orientation = portrait
fullscreen = 0

android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a
android.build_tools_version = 34.0.0
android.skip_update = False
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,READ_MEDIA_FILES,MANAGE_EXTERNAL_STORAGE
android.gradle_dependencies = androidx.core:core:1.12.0

# ✅ مرآة PyPI: حل مشكلة HTTP 403
pypi_index_url = https://pypi.tuna.tsinghua.edu.cn/simple

# ✅ استخدام النسخة المحلية من python-for-android
p4a.source_dir = ./.buildozer/android/platform/python-for-android
p4a.branch = develop

[buildozer]
log_level = 2
