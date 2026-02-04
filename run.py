
# run.py - ساده برای ریشه پروژه
import os
import sys


def main():
    """تابع اصلی اجرا"""

    print("=" * 50)
    print("🌐 Web Crawler & Analyzer")
    print("=" * 50)

    # بررسی وجود فایل‌های ضروری
    required_files = ["spider.py", "ui.py"]
    missing_files = []

    print("\n🔍 Checking required files:")
    for file in required_files:
        if os.path.exists(file):
            print(f"   ✅ {file}")
        else:
            print(f"   ❌ {file} (missing)")
            missing_files.append(file)

    if missing_files:
        print(f"\n❌ Missing files: {', '.join(missing_files)}")
        print("Please make sure all files are in the project root.")
        input("\nPress Enter to exit...")
        sys.exit(1)

    # بررسی نیازمندی‌ها
    print("\n📦 Checking requirements:")
    requirements = ['customtkinter', 'scrapy', 'matplotlib', 'numpy']

    for req in requirements:
        try:
            __import__(req)
            print(f"   ✅ {req}")
        except ImportError:
            print(f"   ❌ {req} (missing)")
            print(f"      Install with: pip install {req}")

    # ایجاد پوشه‌های لازم
    os.makedirs("output", exist_ok=True)
    os.makedirs("fonts", exist_ok=True)

    print("\n🚀 Starting application...")

    # اجرای برنامه
    try:
        # این خط برای جلوگیری از خطای matplotlib
        import matplotlib
        matplotlib.use('TkAgg')

        from ui import App
        print("✅ UI imported successfully")
        app = App()
        app.mainloop()
    except ImportError as e:
        print(f"\n❌ Import error: {e}")
        print(f"📁 Current directory: {os.getcwd()}")
        print(f"📁 Files in directory:")
        for file in os.listdir():
            print(f"   - {file}")
        input("\nPress Enter to exit...")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")


if __name__ == "__main__":
    main()