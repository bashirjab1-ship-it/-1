[app]
title = النظام المحاسبي تخليص
package.name = accont
package.domain = com.bashirjab
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,csv,json,db,xml,html
version = 0.1

requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,openpyxl,arabic-reshaper,python-bidi,plyer,fpdf2==2.7.6,fonttools==4.28.5

orientation = portrait
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a
android.build_tools_version = 34.0.0
android.skip_update = False

android.gradle_dependencies = androidx.core:core:1.12.0
android.add_xml = res/xml/file_paths.xml
# ❌ لا تضع android.extra_manifest_xml هنا (موجود في AndroidManifest.tmpl.xml)

android.build_src = 1

p4a.branch = master

[buildozer]
log_level = 2
