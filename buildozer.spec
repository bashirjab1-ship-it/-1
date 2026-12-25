[app]
title = النظام المحاسبي تخليص
package.name = accont
package.domain = com.bashirjab
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,csv,json,db,xml,html
version = 0.1

# تثبيت python3 على 3.12.x لتفادي مشاكل وصفات p4a مع 3.14 (مثل android/pyjnius)
requirements = python3==3.12.7,kivy==2.3.0,openpyxl,arabic-reshaper,python-bidi,plyer,fpdf2==2.7.6,fonttools==4.28.5

orientation = portrait
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a, armeabi-v7a
android.build_tools_version = 34.0.0
android.skip_update = False

# إضافات مهمة
android.gradle_dependencies = androidx.core:core:1.12.0
android.add_xml = res/xml/file_paths.xml
android.extra_manifest_xml = <provider android:name="androidx.core.content.FileProvider" android:authorities="${applicationId}.fileprovider" android:exported="false" android:grantUriPermissions="true"><meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/file_paths"/></provider>

android.build_src = 1

# التحويل إلى develop يمنح وصفات أحدث وأكثر توافقًا من master
p4a.branch = develop

[buildozer]
log_level = 2
