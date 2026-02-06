[app]
title = Tactile Navigator
package.name = tactilenavigator
package.domain = org.tactilenavigator
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.1
version.regex = __version__ = ['"](.*)["]
version.filename = %(source.dir)s/main.py

requirements = python3,kivy,numpy,opencv-python-headless,pyjnius

orientation = portrait
android.permissions = CAMERA, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 33
android.archs = arm64-v8a,armeabi-v7a
android.wakelock = True
android.entrypoints = org.kivy.android.PythonActivity
android.features = android.hardware.camera,android.hardware.camera.autofocus
android.allow_backup = True

buildozer.python3 = True
