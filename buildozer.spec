[app]
title = النظام المحاسبي تخليص
package.name = hssystem
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,csv,json,db,xml
version = 0.1

# المتطلبات الأساسية (تم تثبيت الإصدارات لتجنب التنزيلات غير الضرورية)
requirements = python3,hostpython3,kivy==2.3.0,openpyxl,arabic-reshaper,python-bidi,plyer,reportlab
orientation = portrait
fullscreen = 0

# إعدادات أندرويد
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a
android.build_tools_version = 34.0.0

# ✅ الأهم: تخطي محاولة تحديث SDK لمنع خطأ 403 من سيرفرات Google
android.skip_update = True

android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,READ_MEDIA_FILES,MANAGE_EXTERNAL_STORAGE
android.gradle_dependencies = androidx.core:core:1.12.0

# ✅ استخدام مرآة PyPI لتجنب 403 عند تنزيل حزم بايثون
pypi_index_url = https://pypi.tuna.tsinghua.edu.cn/simple

# ✅ استخدام النسخة المحلية من python-for-android
p4a.source_dir = ./.buildozer/android/platform/python-for-android
p4a.branch = develop
- name: Patch p4a User-Agent to Mozilla
  run: |
    RECIPE_FILE=".buildozer/android/platform/python-for-android/pythonforandroid/recipe.py"
    if [ -f "$RECIPE_FILE" ]; then
      sed -i "s/('User-agent', 'Wget\/1.0')/('User-agent', 'Mozilla\/5.0')/g" "$RECIPE_FILE"
      sed -i "s/('User-agent', 'Python-urllib\/[0-9.]*')/('User-agent', 'Mozilla\/5.0')/g" "$RECIPE_FILE"
      echo "=== Verify patch ==="
      grep -n "User-agent" "$RECIPE_FILE" || true
    fi
log_level = 2
