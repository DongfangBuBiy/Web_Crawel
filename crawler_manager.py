
import subprocess
import sys
import os
import json
import time
import threading
from tkinter import messagebox


def run_crawler(url, app_instance=None):
    """
    اجرای اسپایدر برای URL داده شده

    Args:
        url: آدرس وبسایت
        app_instance: نمونه برنامه UI برای به‌روزرسانی وضعیت
    """
    try:
        # پاک کردن داده‌های قدیمی
        data_path = "output/data.json"
        if os.path.exists(data_path):
            os.remove(data_path)

        # ساخت دستور اسکراپی
        cmd = [
            sys.executable,
            "-m",
            "scrapy",
            "runspider",
            "spider.py",
            "-a",
            f"domain={url}",
            "--nolog"
        ]

        # به‌روزرسانی وضعیت
        if app_instance:
            app_instance.update_status("Starting crawler...", "yellow")

        # اجرای اسپایدر
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode == 0:
            # بررسی وجود فایل داده
            time.sleep(2)

            success = check_and_update_data(url, app_instance)
            if success and app_instance:
                app_instance.after(0, lambda: messagebox.showinfo(
                    "Success",
                    f"Successfully crawled {url}\nData saved to output/data.json"
                ))
        else:
            error_msg = result.stderr[:100] if result.stderr else "Unknown error"
            if app_instance:
                app_instance.update_status(f"Error: {error_msg}", "red")

    except subprocess.TimeoutExpired:
        if app_instance:
            app_instance.update_status("Crawling timeout", "red")
    except Exception as e:
        if app_instance:
            app_instance.update_status(f"Error: {str(e)}", "red")
    finally:
        if app_instance:
            app_instance.start_btn.configure(state="normal")


def check_and_update_data(url, app_instance=None):
    """
    بررسی و به‌روزرسانی داده‌های ذخیره شده

    Returns:
        bool: آیا داده با موفقیت ذخیره شد؟
    """
    if not os.path.exists("output/data.json"):
        if app_instance:
            app_instance.update_status("Data file not created", "red")
        return False

    try:
        with open("output/data.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        if data and len(data) > 0:
            latest_url = data[-1].get('url', url)
            if app_instance:
                app_instance.update_status(f"Crawled: {latest_url}", "green")
            return True
        else:
            if app_instance:
                app_instance.update_status("No data collected", "orange")
            return False

    except Exception as e:
        if app_instance:
            app_instance.update_status(f"Error reading data: {e}", "red")
        return False


def simple_crawl(url):
    """
    یک تابع ساده کراول بدون رابط کاربری
    برای استفاده در اسکریپت‌های دیگر
    """
    print(f"🔄 Crawling {url}...")

    # حذف داده قدیمی
    if os.path.exists("output/data.json"):
        os.remove("output/data.json")

    # اجرای کراولر
    cmd = [
        sys.executable,
        "-m",
        "scrapy",
        "runspider",
        "spider.py",
        "-a",
        f"domain={url}",
        "--nolog"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

    if result.returncode == 0:
        time.sleep(2)
        if os.path.exists("output/data.json"):
            with open("output/data.json", "r", encoding="utf-8") as f:
                data = json.load(f)
            print(f"✅ Successfully crawled {len(data)} pages")
            return True

    print(f"❌ Failed to crawl {url}")
    return False