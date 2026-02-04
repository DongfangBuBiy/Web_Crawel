# ui.py - رابط کاربری فارسی - نسخه نهایی و کامل
import sys
import os
from pathlib import Path
import customtkinter as ctk
import subprocess
import json
import threading
import time
import matplotlib

matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re
from collections import Counter
import tkinter as tk
from tkinter import messagebox, filedialog
import pyperclip

# ======================
# تنظیمات اولیه
# ======================
PROJECT_ROOT = Path.cwd()
print(f"📁 مسیر پروژه: {PROJECT_ROOT}")

# ایجاد پوشه‌های لازم
(PROJECT_ROOT / "output").mkdir(exist_ok=True)
(PROJECT_ROOT / "fonts").mkdir(exist_ok=True)

# تنظیمات customtkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ======================
# توابع تحلیل داده - اصلاح شده برای ساختار جدید spider.py
# ======================

def load_data():
    """بارگذاری داده‌ها از فایل JSON - ✅ ساده و قابل اعتماد"""
    data_path = PROJECT_ROOT / "output" / "data.json"

    if not data_path.exists():
        print("❌ فایل data.json یافت نشد")
        return []

    try:
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # تبدیل دیکشنری به لیست
        if isinstance(data, dict):
            data = [data]

        # ✅ فیلتر صفحات معتبر: فقط صفحاتی که حداقل یکی از ساختارهای اصلی را دارند
        valid_data = []
        for page in data:
            if isinstance(page, dict):
                # صفحه معتبر است اگر حداقل یکی از این کلیدها را داشته باشد
                if any(key in page for key in ['basic_info', 'structure', 'content', 'url', 'title']):
                    # حذف صفحاتی که فقط خطا دارند
                    if 'error' not in page:
                        valid_data.append(page)
                    else:
                        print(f"❌ صفحه با خطا نادیده گرفته شد: {page.get('error', 'نامشخص')}")

        print(f"✅ {len(valid_data)} صفحه معتبر از {len(data)} آیتم بارگذاری شد")
        return valid_data

    except json.JSONDecodeError as e:
        print(f"❌ خطای JSON: {e}")
        return []
    except Exception as e:
        print(f"❌ خطا در بارگذاری داده: {e}")
        import traceback
        traceback.print_exc()
        return []


def analyze_structural(data):
    """تحلیل ساختاری داده‌ها - سازگار با ساختار جدید spider.py"""
    if not data:
        return {}

    analysis = {
        'tags': {},
        'dom': {},
        'links': {},
        'resources': {},
        'html_info': {}
    }

    for page in data:
        # استخراج از ساختار جدید
        structure = page.get('structure', {})
        links_info = page.get('links', {})
        resources_info = page.get('resources', {})

        # تحلیل تگ‌ها
        tags = structure.get('html_tags', {})
        for tag, count in tags.items():
            analysis['tags'][tag] = analysis['tags'].get(tag, 0) + count

        # تحلیل DOM
        dom_depth = structure.get('dom_depth', 0)
        analysis['dom']['depth'] = max(analysis['dom'].get('depth', 0), dom_depth)

        # ✅ تحلیل لینک‌ها - سازگار با هر دو ساختار
        analysis['links']['internal_links'] = analysis['links'].get('internal_links', 0) + links_info.get(
            'internal_links', links_info.get('internal', 0))
        analysis['links']['external_links'] = analysis['links'].get('external_links', 0) + links_info.get(
            'external_links', links_info.get('external', 0))
        analysis['links']['nofollow_links'] = analysis['links'].get('nofollow_links', 0) + links_info.get(
            'nofollow_links', links_info.get('nofollow', 0))
        analysis['links']['broken_links'] = analysis['links'].get('broken_links', 0) + links_info.get('broken_links',
                                                                                                      links_info.get(
                                                                                                          'broken', 0))
        analysis['links']['total_links'] = analysis['links'].get('total_links', 0) + links_info.get('total', 0)

        # ✅ تحلیل منابع - پشتیبانی از هر دو فرمت (آرایه و عدد)
        images = resources_info.get('images', [])
        scripts = resources_info.get('scripts', [])
        stylesheets = resources_info.get('stylesheets', [])

        analysis['resources']['images'] = analysis['resources'].get('images', 0) + (
            len(images) if isinstance(images, list) else images)
        analysis['resources']['scripts'] = analysis['resources'].get('scripts', 0) + (
            len(scripts) if isinstance(scripts, list) else scripts)
        analysis['resources']['stylesheets'] = analysis['resources'].get('stylesheets', 0) + (
            len(stylesheets) if isinstance(stylesheets, list) else stylesheets)

    return analysis


def analyze_content(data):
    """تحلیل محتوایی داده‌ها - سازگار با ساختار جدید spider.py"""
    if not data:
        return {}

    analysis = {
        'text_stats': {},
        'readability': {},
        'keywords': {},
        'headings': {},
        'language': {}
    }

    all_keywords = []
    all_headings = {'h1': [], 'h2': [], 'h3': [], 'h4': [], 'h5': [], 'h6': []}
    languages = []

    for page in data:
        # استخراج از ساختار جدید
        content = page.get('content', {})
        headings_info = page.get('headings', {})
        paragraphs_info = page.get('paragraphs', {})
        keywords_info = page.get('keywords', {})

        # آمار متن
        for stat in ['text_length', 'word_count', 'unique_word_count', 'sentence_count']:
            analysis['text_stats'][stat] = analysis['text_stats'].get(stat, 0) + content.get(stat, 0)

        # پاراگراف‌ها (از دو منبع ممکن)
        paragraph_count = paragraphs_info.get('count', content.get('paragraph_count', 0))
        analysis['text_stats']['paragraph_count'] = analysis['text_stats'].get('paragraph_count', 0) + paragraph_count

        # خوانایی
        readability = content.get('readability_score', 50)
        analysis['readability']['scores'] = analysis['readability'].get('scores', []) + [readability]

        # ✅ کلمات کلیدی - از بخش keywords نه content
        keywords = keywords_info.get('top_keywords', content.get('top_keywords', []))

        # پردازش فرمت‌های مختلف
        for kw in keywords:
            if isinstance(kw, list) and len(kw) >= 2:
                all_keywords.append(str(kw[0]))
            elif isinstance(kw, dict) and 'keyword' in kw:
                all_keywords.append(str(kw['keyword']))
            elif isinstance(kw, str) and len(kw) > 1:
                all_keywords.append(kw.lower())

        # ✅ تیترها - پشتیبانی از هر دو ساختار (h1_list و h1)
        for level in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            # اولویت ۱: کلید صحیح (h1_list)
            key_list = f'{level}_list'
            headings_list = headings_info.get(key_list, [])

            # اولویت ۲: کلید قدیمی (h1)
            if not headings_list:
                headings_list = headings_info.get(level, [])

            if isinstance(headings_list, list):
                all_headings[level].extend([str(h) for h in headings_list if h])

        # زبان
        languages.append(content.get('language', 'unknown'))

    # محاسبه میانگین‌ها
    if data:
        for stat in analysis['text_stats']:
            analysis['text_stats'][stat] = analysis['text_stats'][stat] / len(data)

    if analysis['readability'].get('scores'):
        analysis['readability']['average'] = float(np.mean(analysis['readability']['scores']))

    # تحلیل کلمات کلیدی
    if all_keywords:
        kw_counter = Counter(all_keywords)
        analysis['keywords']['top'] = kw_counter.most_common(20)

    # تحلیل تیترها
    for level in all_headings:
        analysis['headings'][f'{level}_count'] = len(all_headings[level])
        analysis['headings'][f'{level}_samples'] = all_headings[level][:5]

    # تحلیل زبان
    if languages:
        lang_counter = Counter(languages)
        analysis['language']['distribution'] = dict(lang_counter.most_common())
        analysis['language']['primary'] = max(lang_counter, key=lang_counter.get)

    return analysis


def plot_structural_analysis(analysis):
    """نمودار تحلیل ساختاری - فقط نمودارهای دایره‌ای"""
    if not analysis:
        return None

    # فقط یک نمودار دایره‌ای برای لینک‌ها
    fig, ax = plt.subplots(figsize=(10, 8))

    # نمودار دایره‌ای لینک‌ها
    links = analysis.get('links', {})
    if links:
        link_types = ['داخلی', 'خارجی', 'Nofollow', 'شکسته']
        link_counts = [
            links.get('internal_links', 0),
            links.get('external_links', 0),
            links.get('nofollow_links', 0),
            links.get('broken_links', 0)
        ]

        # حذف مقادیر صفر
        link_types_clean = [t for t, c in zip(link_types, link_counts) if c > 0]
        link_counts_clean = [c for c in link_counts if c > 0]

        if link_counts_clean:
            colors = ['#2ecc71', '#e74c3c', '#f39c12', '#95a5a6'][:len(link_types_clean)]
            wedges, texts, autotexts = ax.pie(
                link_counts_clean,
                labels=link_types_clean,
                autopct='%1.1f%%',
                colors=colors,
                startangle=90,
                textprops={'fontsize': 13, 'fontweight': 'bold'},
                wedgeprops={'edgecolor': 'white', 'linewidth': 2}
            )

            # تنظیم رنگ متن‌ها
            for text in texts:
                text.set_color('#2c3e50')
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')

            ax.set_title('توزیع لینک‌ها', fontsize=16, fontweight='bold', color='#2c3e50', pad=20)
            ax.axis('equal')

    plt.tight_layout()
    return fig


def plot_content_analysis(analysis):
    """نمودار تحلیل محتوایی - فقط نمودارهای دایره‌ای"""
    if not analysis:
        return None

    fig, axes = plt.subplots(2, 2, figsize=(12, 10))

    # نمودار 1: خوانایی (دایره‌ای)
    readability = analysis.get('readability', {}).get('average', 0)
    ax1 = axes[0, 0]

    # انتخاب رنگ بر اساس امتیاز
    if readability >= 70:
        bar_color = '#2ecc71'  # سبز
    elif readability >= 40:
        bar_color = '#f39c12'  # نارنجی
    else:
        bar_color = '#e74c3c'  # قرمز

    wedges, texts, autotexts = ax1.pie(
        [readability, 100 - readability],
        labels=['خوانایی', ''],
        autopct=lambda pct: f'{readability:.1f}' if pct > 50 else '',
        colors=[bar_color, '#ecf0f1'],
        startangle=90,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}
    )
    ax1.set_title('امتیاز خوانایی', fontsize=14, fontweight='bold', color='#2c3e50')
    ax1.axis('equal')

    # نمودار 2: زبان (دایره‌ای)
    language = analysis.get('language', {}).get('distribution', {})
    if language:
        ax2 = axes[0, 1]
        lang_labels = list(language.keys())[:5]
        lang_values = list(language.values())[:5]

        lang_names = {'fa': 'فارسی', 'en': 'انگلیسی', 'unknown': 'نامشخص'}
        lang_labels_named = [lang_names.get(l, l) for l in lang_labels]

        colors2 = plt.cm.Set3(np.linspace(0.1, 0.9, len(lang_labels)))
        wedges2, texts2, autotexts2 = ax2.pie(
            lang_values,
            labels=lang_labels_named,
            autopct='%1.1f%%',
            colors=colors2,
            startangle=90,
            textprops={'fontsize': 11},
            wedgeprops={'edgecolor': 'white', 'linewidth': 2}
        )
        ax2.set_title('توزیع زبان', fontsize=14, fontweight='bold', color='#2c3e50')
        ax2.axis('equal')

    # نمودار 3: نوع سایت (دایره‌ای)
    site_types = []
    for page in load_data():
        content = page.get('content', {})
        site_type = content.get('site_type', 'عمومی')
        site_types.append(site_type)

    if site_types:
        ax3 = axes[1, 0]
        site_counter = Counter(site_types)
        top_sites = dict(site_counter.most_common(5))

        colors3 = plt.cm.Pastel1(np.linspace(0.1, 0.9, len(top_sites)))
        wedges3, texts3, autotexts3 = ax3.pie(
            top_sites.values(),
            labels=top_sites.keys(),
            autopct='%1.1f%%',
            colors=colors3,
            startangle=90,
            textprops={'fontsize': 11},
            wedgeprops={'edgecolor': 'white', 'linewidth': 2}
        )
        ax3.set_title('انواع سایت', fontsize=14, fontweight='bold', color='#2c3e50')
        ax3.axis('equal')

    # نمودار 4: امتیاز کلی (دایره‌ای)
    overall_scores = []
    for page in load_data():
        quality = page.get('quality_metrics', {})
        score = quality.get('overall_score', 0)
        if isinstance(score, (int, float)):
            overall_scores.append(score)

    if overall_scores:
        ax4 = axes[1, 1]
        avg_score = np.mean(overall_scores)

        if avg_score >= 80:
            score_color = '#2ecc71'
        elif avg_score >= 60:
            score_color = '#f39c12'
        else:
            score_color = '#e74c3c'

        wedges4, texts4, autotexts4 = ax4.pie(
            [avg_score, 100 - avg_score],
            labels=['امتیاز کلی', ''],
            autopct=lambda pct: f'{avg_score:.1f}' if pct > 50 else '',
            colors=[score_color, '#ecf0f1'],
            startangle=90,
            wedgeprops={'edgecolor': 'white', 'linewidth': 2}
        )
        ax4.set_title('امتیاز کلی صفحات', fontsize=14, fontweight='bold', color='#2c3e50')
        ax4.axis('equal')

    plt.suptitle('تحلیل محتوایی صفحات وب', fontsize=16, fontweight='bold', color='#2c3e50', y=1.02)
    plt.tight_layout()
    return fig


# ======================
# کلاس رابط کاربری اصلی - نسخه کامل
# ======================

# ======================
# کلاس رابط کاربری اصلی - نسخه نهایی و کامل
# ======================

# ======================
# کلاس رابط کاربری اصلی - نسخه نهایی و کامل
# ======================

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🌐 تحلیلگر پیشرفته وب")
        self.geometry("1400x900")
        self.center_window()
        print("✅ رابط کاربری بارگذاری شد")
        self.create_widgets()

        # بارگذاری داده‌های اولیه
        data = load_data()
        if data != None:

            self.update_status(f"داده بارگذاری شد: {len(data)} صفحه", "green")
        else:
            self.update_status("آماده - هنوز داده‌ای نیست", "yellow")

    def center_window(self):
        """مرکز کردن پنجره"""
        self.update_idletasks()
        width = 1400
        height = 900
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

    def create_widgets(self):
        """ایجاد ویجت‌ها - با فونت بزرگتر و سایز نمایش حداکثری"""
        main_frame = ctk.CTkFrame(self, fg_color="#2c3e50")
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)

        # ==================== هدر برنامه ====================
        header_frame = ctk.CTkFrame(main_frame, fg_color="#34495e", height=70)
        header_frame.pack(fill="x", padx=0, pady=(0, 8))
        header_frame.pack_propagate(False)

        title_label = ctk.CTkLabel(
            header_frame,
            text="🌐 تحلیلگر و خزنده وب پیشرفته",
            font=("B Nazanin", 28, "bold"),
            text_color="#ecf0f1"
        )
        title_label.pack(side="left", padx=25, pady=15)

        version_label = ctk.CTkLabel(
            header_frame,
            text="نسخه ۲.۰",
            font=("B Nazanin", 15),
            text_color="#bdc3c7"
        )
        version_label.pack(side="right", padx=25, pady=15)

        # ==================== بخش جستجوی URL ====================
        search_frame = ctk.CTkFrame(main_frame, fg_color="#34495e")
        search_frame.pack(fill="x", padx=0, pady=(0, 10))

        search_label = ctk.CTkLabel(
            search_frame,
            text="🔍 جستجوی URL:",
            font=("B Nazanin", 19, "bold"),
            text_color="#ecf0f1"
        )
        search_label.pack(side="left", padx=(25, 12), pady=12)

        url_control_frame = ctk.CTkFrame(search_frame, fg_color="transparent")
        url_control_frame.pack(side="left", fill="x", expand=True, padx=(0, 15), pady=8)

        self.url_entry = ctk.CTkEntry(
            url_control_frame,
            placeholder_text="آدرس وبسایت را وارد کنید... مثال: https://example.com",
            height=50,
            font=("B Nazanin", 17),
            corner_radius=10,
            border_color="#3498db",
            fg_color="#2c3e50",
            text_color="#ecf0f1"
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.url_entry.insert(0, "https://example.com")

        url_buttons_frame = ctk.CTkFrame(url_control_frame, fg_color="transparent")
        url_buttons_frame.pack(side="left", padx=5)

        self.copy_url_btn = ctk.CTkButton(
            url_buttons_frame,
            text="📋 کپی",
            command=self.copy_url_to_clipboard,
            width=85,
            height=45,
            font=("B Nazanin", 16, "bold"),
            fg_color="#3498db",
            hover_color="#2980b9",
            corner_radius=10
        )
        self.copy_url_btn.pack(side="left", padx=2, pady=3)

        self.paste_url_btn = ctk.CTkButton(
            url_buttons_frame,
            text="📎 چسباندن",
            command=self.paste_url_from_clipboard,
            width=100,
            height=45,
            font=("B Nazanin", 16, "bold"),
            fg_color="#9b59b6",
            hover_color="#8e44ad",
            corner_radius=10
        )
        self.paste_url_btn.pack(side="left", padx=2, pady=3)

        self.clear_url_btn = ctk.CTkButton(
            url_buttons_frame,
            text="🧹 پاک کردن",
            command=self.clear_url_entry,
            width=100,
            height=45,
            font=("B Nazanin", 16, "bold"),
            fg_color="#e74c3c",
            hover_color="#c0392b",
            corner_radius=10
        )
        self.clear_url_btn.pack(side="left", padx=2, pady=3)

        self.crawl_button = ctk.CTkButton(
            search_frame,
            text="🚀 شروع کراول",
            command=self.start_crawl,
            width=150,
            height=55,
            font=("B Nazanin", 18, "bold"),
            fg_color="#2ecc71",
            hover_color="#27ae60",
            corner_radius=12,
            border_width=2,
            border_color="#27ae60"
        )
        self.crawl_button.pack(side="right", padx=(0, 25), pady=10)

        # ==================== بخش تحلیل ساختاری ====================
        structural_frame = ctk.CTkFrame(main_frame, fg_color="#34495e", corner_radius=12)
        structural_frame.pack(fill="x", padx=0, pady=(0, 6))

        struct_title = ctk.CTkLabel(
            structural_frame,
            text="🏗️ تحلیل ساختاری صفحات",
            font=("B Nazanin", 21, "bold"),
            text_color="#3498db"
        )
        struct_title.pack(pady=(10, 8))

        struct_buttons_frame = ctk.CTkFrame(structural_frame, fg_color="transparent")
        struct_buttons_frame.pack(pady=(0, 8))

        struct_buttons = [
            ("🧱 تحلیل تگ‌های HTML", self.analyze_html_tags, "#3498db"),
            ("🌳 تحلیل ساختار DOM", self.analyze_dom_structure, "#2980b9"),
            ("🔗 تحلیل لینک‌ها", self.analyze_links, "#1abc9c"),
            ("🖼️ تحلیل منابع", self.analyze_resources, "#16a085"),
            ("📊 نمودار ساختاری", lambda: self.show_structural_chart(), "#9b59b6"),
        ]

        for text, command, color in struct_buttons:
            btn = ctk.CTkButton(
                struct_buttons_frame,
                text=text,
                command=command,
                width=185,
                height=45,
                font=("B Nazanin", 16, "bold"),
                fg_color=color,
                hover_color=self.darken_color(color, 22),
                corner_radius=10,
                border_width=2,
                border_color="#2c3e50"
            )
            btn.pack(side="left", padx=6, pady=5)

        # ==================== بخش تحلیل محتوایی ====================
        content_frame = ctk.CTkFrame(main_frame, fg_color="#34495e", corner_radius=12)
        content_frame.pack(fill="x", padx=0, pady=(0, 6))

        content_title = ctk.CTkLabel(
            content_frame,
            text="📝 تحلیل محتوایی صفحات",
            font=("B Nazanin", 21, "bold"),
            text_color="#e74c3c"
        )
        content_title.pack(pady=(10, 8))

        content_buttons_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        content_buttons_frame.pack(pady=(0, 8))

        content_buttons = [
            ("📊 آمار متن", self.analyze_text_stats, "#e74c3c"),
            ("📖 تحلیل خوانایی", self.analyze_readability, "#c0392b"),
            ("🔑 کلمات کلیدی", self.analyze_keywords, "#d35400"),
            ("📑 تحلیل تیترها", self.analyze_headings, "#e67e22"),
            ("🌍 تحلیل زبان", self.analyze_language, "#f39c12"),
        ]

        for text, command, color in content_buttons:
            btn = ctk.CTkButton(
                content_buttons_frame,
                text=text,
                command=command,
                width=185,
                height=45,
                font=("B Nazanin", 16, "bold"),
                fg_color=color,
                hover_color=self.darken_color(color, 22),
                corner_radius=10,
                border_width=2,
                border_color="#2c3e50"
            )
            btn.pack(side="left", padx=6, pady=5)

        # ==================== ⭐ بخش عملیات عمومی - کاملاً بازگردانی شده ⭐ ====================
        general_frame = ctk.CTkFrame(main_frame, fg_color="#34495e", corner_radius=12)
        general_frame.pack(fill="x", padx=0, pady=(0, 6))

        general_title = ctk.CTkLabel(
            general_frame,
            text="⚙️ عملیات عمومی",
            font=("B Nazanin", 22, "bold"),
            text_color="#2ecc71"
        )
        general_title.pack(pady=(10, 8))

        general_buttons_frame = ctk.CTkFrame(general_frame, fg_color="transparent")
        general_buttons_frame.pack(pady=(0, 8))

        general_buttons = [
            ("🔄 بارگذاری داده", self.refresh_data, "#2ecc71"),
            ("💾 ذخیره تحلیل", self.save_analysis, "#27ae60"),
            ("📄 خروجی JSON", self.export_json, "#3498db"),
            ("🧹 پاکسازی داده", self.clear_data, "#e74c3c"),
            ("📋 گزارش کامل", self.generate_full_report, "#9b59b6"),
            ("❓ راهنما", self.show_help, "#f39c12"),
        ]

        for text, command, color in general_buttons:
            btn = ctk.CTkButton(
                general_buttons_frame,
                text=text,
                command=command,
                width=165,
                height=48,
                font=("B Nazanin", 17, "bold"),
                fg_color=color,
                hover_color=self.darken_color(color, 22),
                corner_radius=11,
                border_width=2,
                border_color="#2c3e50",
                text_color="#ffffff"
            )
            btn.pack(side="left", padx=8, pady=6)

        # ==================== 🌟 ناحیه نمایش نتایج - سایز حداکثری (بدون تب‌ها) 🌟 ====================
        display_frame = ctk.CTkFrame(main_frame, fg_color="#34495e", corner_radius=0)
        display_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self.display_content = ctk.CTkFrame(display_frame, fg_color="#2c3e50", corner_radius=0)
        self.display_content.pack(fill="both", expand=True, padx=0, pady=0)

        # فریم پیش‌فرض خوشامدگویی
        self.default_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50")
        self.default_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self.welcome_label = ctk.CTkLabel(
            self.default_frame,
            text="✨ خوش آمدید به تحلیلگر وب پیشرفته\n\n"
                 "برای شروع تحلیل:\n"
                 "۱. آدرس وبسایت مورد نظر را در کادر بالا وارد کنید\n"
                 "۲. روی دکمه «🚀 شروع کراول» کلیک کنید\n"
                 "۳. پس از اتمام کراول، دکمه‌های تحلیل را انتخاب نمایید",
            font=("B Nazanin", 26, "bold"),
            text_color="#3498db",
            justify="center",
            wraplength=1150
        )
        self.welcome_label.pack(expand=True, padx=50, pady=70)

        # ==================== 📋 لاگ اجرا - کوچک‌تر و فشرده‌تر (در پایین صفحه) ====================
        log_frame = ctk.CTkFrame(main_frame, fg_color="#2c3e50", corner_radius=0, height=95)
        log_frame.pack(fill="x", padx=0, pady=0)
        log_frame.pack_propagate(False)

        log_title = ctk.CTkLabel(
            log_frame,
            text="📋 لاگ اجرا",
            font=("B Nazanin", 15, "bold"),
            text_color="#9b59b6"
        )
        log_title.pack(pady=(6, 3))

        self.log_text = ctk.CTkTextbox(
            log_frame,
            font=("B Nazanin", 13),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#bdc3c7",
            border_color="#34495e",
            height=55,
            scrollbar_button_color="#3498db",
            scrollbar_button_hover_color="#2980b9"
        )
        self.log_text.pack(fill="both", expand=True, padx=15, pady=(0, 5))
        self.log_text.insert("1.0", "📋 آماده به کار...\n" + "─" * 55 + "\n")
        self.log("✅ سیستم آماده است")
        self.log(f"📁 مسیر: {PROJECT_ROOT}")

        # ==================== نوار وضعیت - فشرده‌تر ====================
        status_frame = ctk.CTkFrame(main_frame, fg_color="#2c3e50", height=40)
        status_frame.pack(fill="x", padx=0, pady=0)
        status_frame.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="🟢 آماده",
            font=("B Nazanin", 14, "bold"),
            text_color="#2ecc71"
        )
        self.status_label.pack(side="left", padx=18, pady=8)

        self.page_count_label = ctk.CTkLabel(
            status_frame,
            text="📄 صفحات: ۰",
            font=("B Nazanin", 14, "bold"),
            text_color="#3498db"
        )
        self.page_count_label.pack(side="left", padx=18, pady=8)

        system_info = ctk.CTkLabel(
            status_frame,
            text=f"🖥️ {os.name}",
            font=("B Nazanin", 12),
            text_color="#95a5a6"
        )
        system_info.pack(side="right", padx=18, pady=8)

    def darken_color(self, color, percent):
        """تیره کردن رنگ"""
        try:
            if color.startswith('#'):
                color = color.lstrip('#')
                rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
                darkened = tuple(max(0, int(c * (100 - percent) / 100)) for c in rgb)
                return f'#{darkened[0]:02x}{darkened[1]:02x}{darkened[2]:02x}'
        except:
            pass
        return color

    # ==================== توابع کنترل URL ====================
    def copy_url_to_clipboard(self):
        url = self.url_entry.get().strip()
        if url:
            try:
                pyperclip.copy(url)
                self.log(f"✅ URL کپی شد: {url}")
                messagebox.showinfo("کپی موفق", "آدرس URL با موفقیت کپی شد.")
                self.copy_url_btn.configure(text="✅ کپی شد", fg_color="#2ecc71")
                self.after(2000, lambda: self.copy_url_btn.configure(text="📋 کپی", fg_color="#3498db"))
            except Exception as e:
                self.log(f"❌ خطا در کپی URL: {e}")
                messagebox.showerror("خطا", f"خطا در کپی URL:\n{str(e)}")
        else:
            messagebox.showwarning("هشدار", "فیلد URL خالی است.")

    def paste_url_from_clipboard(self):
        try:
            url = pyperclip.paste().strip()
            if url:
                self.url_entry.delete(0, "end")
                self.url_entry.insert(0, url)
                self.log(f"✅ URL چسبانده شد: {url}")
                self.paste_url_btn.configure(text="✅ چسبانده شد", fg_color="#2ecc71")
                self.after(2000, lambda: self.paste_url_btn.configure(text="📎 چسباندن", fg_color="#9b59b6"))
            else:
                messagebox.showwarning("هشدار", "کلیپ‌بورد خالی است یا حاوی URL نمی‌باشد.")
        except Exception as e:
            self.log(f"❌ خطا در چسباندن URL: {e}")
            messagebox.showerror("خطا", f"خطا در چسباندن URL:\n{str(e)}")

    def clear_url_entry(self):
        self.url_entry.delete(0, "end")
        self.log("فیلد URL پاک شد")
        self.clear_url_btn.configure(text="✅ پاک شد", fg_color="#2ecc71")
        self.after(2000, lambda: self.clear_url_btn.configure(text="🧹 پاک کردن", fg_color="#e74c3c"))

    # ==================== توابع لاگ و وضعیت ====================
    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.configure(state="normal")
        self.log_text.insert("end", log_entry)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def update_status(self, message, color="green"):
        colors = {"green": "#2ecc71", "yellow": "#f39c12", "red": "#e74c3c", "blue": "#3498db", "purple": "#9b59b6"}
        color_code = colors.get(color, "#2ecc71")
        emoji = "🟢" if color == "green" else "🟡" if color == "yellow" else "🔴" if color == "red" else "🔵"
        self.status_label.configure(text=f"{emoji} وضعیت: {message}", text_color=color_code)
        self.log(f"وضعیت: {message}")

    def update_page_count(self, count):
        self.page_count_label.configure(text=f"📄 صفحات: {count}")

    # ==================== ⭐ متد جدید: خروجی JSON (کامل) ⭐ ====================
    def export_json(self):
        """خروجی JSON - ذخیره داده‌های خام کراول شده به صورت JSON"""
        data = load_data()
        if data != None:
            messagebox.showerror("❌ خطا", "❌ داده‌ای برای خروجی وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("📄 فایل JSON", "*.json"), ("📁 همه فایل‌ها", "*.*")],
            initialfile="داده_تحلیل_وب.json",
            title="ذخیره داده‌های خام به صورت JSON"
        )

        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)

            messagebox.showinfo(
                "✅ موفقیت",
                f"داده‌ها با موفقیت ذخیره شدند!\n"
                f"📁 مسیر: {file_path}\n"
                f"📊 تعداد صفحات: {len(data)}"
            )

            self.log(f"✅ داده‌ها به صورت JSON ذخیره شدند: {file_path}")
            self.update_status("✅ داده‌ها به صورت JSON ذخیره شدند", "green")

        except PermissionError:
            messagebox.showerror("❌ خطا", "دسترسی به فایل مسدود است.\nلطفاً مسیر دیگری انتخاب کنید.")
            self.log("❌ خطای دسترسی در ذخیره JSON")
        except Exception as e:
            error_msg = str(e)[:200]
            messagebox.showerror("❌ خطا", f"ذخیره فایل ناموفق بود:\n{error_msg}")
            self.log(f"❌ خطا در ذخیره JSON: {error_msg}")
            import traceback
            traceback.print_exc()

    # ==================== توابع تحلیل ساختاری (کامل) ====================
    def analyze_html_tags(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#3498db",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_structural(data)
        tags = analysis.get('tags', {})

        if not tags:
            report = "❌ هیچ تگ HTML یافت نشد در صفحات کراول شده."
        else:
            sorted_tags = sorted(tags.items(), key=lambda x: x[1], reverse=True)[:25]
            report = "🧱 گزارش تحلیل تگ‌های HTML\n"
            report += "═" * 65 + "\n"
            report += f"📊 تعداد کل تگ‌های مختلف: {len(tags):,}\n"
            report += f"📈 مجموع کل تگ‌ها در تمام صفحات: {sum(tags.values()):,}\n"
            report += "━" * 65 + "\n"
            report += "🥇 تگ‌های پرتکرار:\n"
            report += "━" * 65 + "\n"

            for i, (tag, count) in enumerate(sorted_tags, 1):
                percentage = (count / sum(tags.values())) * 100
                bar_length = int(percentage / 2)
                bar = "█" * bar_length + "░" * (50 - bar_length)
                report += f"{i:2d}. <{tag:15s}> : {count:>8,} بار ({percentage:>5.1f}%)\n"
                report += f"    {bar}\n\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل تگ‌های HTML با موفقیت انجام شد", "blue")
        self.update_page_count(len(data))
        self.log(f"✅ تحلیل تگ‌های HTML برای {len(data)} صفحه انجام شد")

    def analyze_dom_structure(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#2ecc71",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_structural(data)
        dom = analysis.get('dom', {})

        report = "🌳 گزارش تحلیل ساختار DOM\n"
        report += "═" * 65 + "\n"
        report += f"📏 حداکثر عمق درخت DOM در تمام صفحات: {dom.get('depth', 0)} سطح\n\n"
        report += "━" * 65 + "\n"
        report += "📋 جزئیات ساختاری هر صفحه:\n"
        report += "━" * 65 + "\n\n"

        for i, page in enumerate(data, 1):
            structure = page.get('structure', {})
            report += f"📄 صفحه {i}:\n"
            report += f"  • 🌳 عمق DOM: {structure.get('dom_depth', 0)} سطح\n"
            report += f"  • 🧱 تعداد کل تگ‌ها: {structure.get('total_tags', 0):,}\n"
            report += f"  • 🎯 تعداد انواع تگ‌ها: {structure.get('unique_tags', 0)}\n"
            report += f"  • 📄 نسخه HTML: {structure.get('html_version', 'نامشخص')}\n"
            report += f"  • ✅ پشتیبانی از HTML5: {'بله' if structure.get('has_html5') else 'خیر'}\n"
            report += f"  • 🌐 دارای xmlns: {'بله' if structure.get('has_xmlns') else 'خیر'}\n\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل ساختار DOM با موفقیت انجام شد", "blue")
        self.log("✅ تحلیل ساختار DOM انجام شد")

    def analyze_links(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#1abc9c",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_structural(data)
        links = analysis.get('links', {})
        total_links = links.get('total_links', sum(links.values()))

        report = "🔗 گزارش تحلیل لینک‌های صفحه\n"
        report += "═" * 65 + "\n\n"
        report += f"📊 مجموع کل لینک‌ها: {total_links:,}\n\n"
        report += "━" * 65 + "\n"
        report += "📈 توزیع لینک‌ها:\n"
        report += "━" * 65 + "\n\n"

        link_types = [
            ('internal_links', '🔗 لینک‌های داخلی', '#2ecc71'),
            ('external_links', '🌐 لینک‌های خارجی', '#3498db'),
            ('nofollow_links', '🚫 لینک‌های Nofollow', '#f39c12'),
            ('broken_links', '❌ لینک‌های شکسته', '#e74c3c')
        ]

        for link_key, link_name, color in link_types:
            count = links.get(link_key, 0)
            percentage = (count / total_links * 100) if total_links > 0 else 0
            bar_length = int(percentage / 2)
            bar = "█" * bar_length + "░" * (50 - bar_length)
            report += f"{link_name}:\n"
            report += f"  تعداد: {count:>6,} ({percentage:>5.1f}%)\n"
            report += f"  {bar}\n\n"

        # نسبت‌ها و هشدارها
        report += "━" * 65 + "\n"
        report += "📊 نسبت‌ها و توصیه‌ها:\n"
        report += "━" * 65 + "\n\n"

        if links.get('external_links', 0) > 0:
            ratio = links.get('internal_links', 0) / links.get('external_links', 1)
            report += f"• نسبت لینک داخلی به خارجی: {ratio:.2f}\n"
        else:
            report += "• نسبت لینک داخلی به خارجی: ∞ (هیچ لینک خارجی)\n"

        if links.get('broken_links', 0) > 0:
            report += f"\n🚨 هشدار: {links.get('broken_links', 0)} لینک شکسته یافت شد!\n"
            report += "  توصیه: لینک‌های شکسته باید بررسی و تعمیر شوند.\n"

        if links.get('nofollow_links', 0) > total_links * 0.3:
            report += f"\n⚠️ توجه: {links.get('nofollow_links', 0)} لینک Nofollow وجود دارد (بیش از 30% کل لینک‌ها)\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل لینک‌ها با موفقیت انجام شد", "blue")
        self.log("✅ تحلیل لینک‌ها انجام شد")

    def analyze_resources(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#9b59b6",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_structural(data)
        resources = analysis.get('resources', {})

        report = "🖼️ گزارش تحلیل منابع صفحه\n"
        report += "═" * 65 + "\n\n"
        report += "━" * 65 + "\n"
        report += "📊 آمار کلی منابع:\n"
        report += "━" * 65 + "\n\n"

        res_items = [
            ('images', '🖼️ تعداد تصاویر', 'عدد'),
            ('scripts', '📜 تعداد اسکریپت‌ها', 'عدد'),
            ('stylesheets', '🎨 تعداد فایل‌های استایل', 'عدد')
        ]

        for res_key, res_name, unit in res_items:
            count = resources.get(res_key, 0)
            report += f"{res_name}: {count:,} {unit}\n"

        # تحلیل جزئیات تصاویر
        report += "\n━" * 65 + "\n"
        report += "🔍 تحلیل جزئیات تصاویر:\n"
        report += "━" * 65 + "\n\n"

        total_images = resources.get('images', 0)
        images_with_alt = 0

        for page in data:
            page_resources = page.get('resources', {})
            images = page_resources.get('images', [])
            if isinstance(images, list):
                for img in images:
                    if isinstance(img, dict) and img.get('has_alt'):
                        images_with_alt += 1

        if total_images > 0:
            alt_percentage = (images_with_alt / total_images) * 100
            report += f"• ✅ تصاویر دارای متن alt: {images_with_alt:,} ({alt_percentage:.1f}%)\n"

            if alt_percentage < 80:
                report += "  ⚠️ توجه: درصد تصاویر دارای alt کم است (برای سئو و دسترسی‌پذیری مهم است)\n"
                report += "  توصیه: تمام تصاویر باید متن alt مناسب داشته باشند.\n"
            else:
                report += "  ✅ وضعیت خوب: بیش از 80% تصاویر دارای متن alt هستند.\n"
        else:
            report += "• هیچ تصویری یافت نشد.\n"

        # تحلیل فونت‌ها
        total_fonts = 0
        for page in data:
            page_resources = page.get('resources', {})
            fonts = page_resources.get('fonts', [])
            if isinstance(fonts, list):
                total_fonts += len(fonts)

        report += f"\n• 🔤 تعداد فونت‌های استفاده شده: {total_fonts}\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل منابع با موفقیت انجام شد", "blue")
        self.log("✅ تحلیل منابع انجام شد")

    def show_structural_chart(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        analysis = analyze_structural(data)
        fig = plot_structural_analysis(analysis)

        if fig is None:
            messagebox.showerror("خطا", "نمودار ساختاری قابل تولید نیست.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        canvas = FigureCanvasTkAgg(fig, master=self.display_content)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=20)

        self.update_status("نمودار ساختاری نمایش داده شد", "blue")
        self.log("✅ نمودار تحلیل ساختاری نمایش داده شد")

    # ==================== توابع تحلیل محتوایی (کامل) ====================
    def analyze_text_stats(self):
        data = load_data()
        if  not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#e74c3c",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_content(data)
        text_stats = analysis.get('text_stats', {})

        report = "📊 گزارش آمار متن\n"
        report += "═" * 65 + "\n\n"
        report += "━" * 65 + "\n"
        report += "📈 میانگین آمار برای هر صفحه:\n"
        report += "━" * 65 + "\n\n"

        stats_items = [
            ('text_length', '🔤 تعداد کاراکترها', 'کاراکتر'),
            ('word_count', '📝 تعداد کلمات', 'کلمه'),
            ('unique_word_count', '🎯 کلمات منحصربفرد', 'کلمه'),
            ('sentence_count', '📖 تعداد جملات', 'جمله'),
            ('paragraph_count', '📑 تعداد پاراگراف‌ها', 'پاراگراف')
        ]

        for stat_key, stat_name, unit in stats_items:
            value = text_stats.get(stat_key, 0)
            if stat_key == 'text_length':
                report += f"{stat_name}: {value:,.0f} {unit}\n"
            else:
                report += f"{stat_name}: {value:,.1f} {unit}\n"

        # نسبت‌های مهم
        if text_stats.get('word_count', 0) > 0:
            words_per_sentence = text_stats.get('word_count', 0) / text_stats.get('sentence_count', 1)
            chars_per_word = text_stats.get('text_length', 0) / text_stats.get('word_count', 1)

            report += "\n━" * 65 + "\n"
            report += "📐 نسبت‌های مهم:\n"
            report += "━" * 65 + "\n\n"
            report += f"• میانگین کلمات در هر جمله: {words_per_sentence:.1f}\n"
            report += f"• میانگین کاراکترها در هر کلمه: {chars_per_word:.1f}\n"

            # ارزیابی
            if words_per_sentence > 25:
                report += "  ⚠️ توجه: جملات بسیار طولانی هستند (توصیه: کوتاه‌تر کنید)\n"
            elif words_per_sentence < 10:
                report += "  ✅ جملات کوتاه و مختصر هستند.\n"
            else:
                report += "  ✅ طول جملات مناسب است.\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل آمار متن با موفقیت انجام شد", "red")
        self.log("✅ تحلیل آمار متن انجام شد")

    def analyze_readability(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#c0392b",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_content(data)
        readability = analysis.get('readability', {})
        avg_score = readability.get('average', 0)

        report = "📖 گزارش تحلیل خوانایی متن\n"
        report += "═" * 65 + "\n\n"
        report += f"📊 میانگین امتیاز خوانایی: {avg_score:.1f}/100\n\n"

        # سطح خوانایی
        if avg_score >= 80:
            level = "🌟 بسیار آسان"
            evaluation = "متن بسیار ساده و قابل فهم برای عموم مردم"
            color = "#27ae60"
        elif avg_score >= 60:
            level = "✅ آسان"
            evaluation = "متن مناسب برای دانش‌آموزان و عموم مردم"
            color = "#2ecc71"
        elif avg_score >= 40:
            level = "📊 متوسط"
            evaluation = "متن مناسب برای دانشجویان و افراد با تحصیلات متوسط"
            color = "#f39c12"
        elif avg_score >= 20:
            level = "⚠️ سخت"
            evaluation = "متن تخصصی، مناسب برای متخصصان"
            color = "#e67e22"
        else:
            level = "❌ بسیار سخت"
            evaluation = "متن بسیار تخصصی و پیچیده"
            color = "#e74c3c"

        report += "━" * 65 + "\n"
        report += "📈 سطح خوانایی:\n"
        report += "━" * 65 + "\n\n"
        report += f"• سطح: {level}\n"
        report += f"• ارزیابی: {evaluation}\n\n"

        # توصیه‌ها
        report += "━" * 65 + "\n"
        report += "🎯 توصیه‌ها برای بهبود:\n"
        report += "━" * 65 + "\n\n"

        if avg_score < 50:
            report += "• 📏 جملات را کوتاه‌تر کنید (میانگین کمتر از 20 کلمه در جمله)\n"
            report += "• 🔤 از کلمات ساده‌تر و رایج‌تر استفاده کنید\n"
            report += "• 📑 پاراگراف‌ها را کوتاه‌تر کنید (حداکثر 5-6 جمله)\n"
            report += "• 🏗️ ساختار متن را ساده‌تر کنید (استفاده از لیست‌های نقطه‌ای)\n"
        else:
            report += "✅ خوانایی متن در سطح خوبی است!\n"
            report += "• برای بهبود بیشتر، می‌توانید از مثال‌های ملموس استفاده کنید\n"
            report += "• افزودن تصاویر مرتبط می‌تواند درک متن را آسان‌تر کند\n"

        # امتیازهای صفحات
        report += "\n━" * 65 + "\n"
        report += "📊 امتیازهای خوانایی صفحات:\n"
        report += "━" * 65 + "\n\n"

        scores = readability.get('scores', [])
        for i, score in enumerate(scores, 1):
            report += f"📄 صفحه {i}: {score:.1f}/100\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل خوانایی با موفقیت انجام شد", "red")
        self.log("✅ تحلیل خوانایی انجام شد")

    def analyze_keywords(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#d35400",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_content(data)
        keywords = analysis.get('keywords', {}).get('top', [])

        report = "🔑 گزارش تحلیل کلمات کلیدی\n"
        report += "═" * 65 + "\n\n"

        if not keywords:
            report += "❌ هیچ کلمه کلیدی یافت نشد."
        else:
            total_occurrences = sum(count for _, count in keywords)
            report += f"📊 تعداد کلمات کلیدی شناسایی شده: {len(keywords)}\n"
            report += f"📈 کل تکرارها: {total_occurrences:,}\n\n"
            report += "━" * 65 + "\n"
            report += "🥇 کلمات کلیدی پرتکرار:\n"
            report += "━" * 65 + "\n\n"

            for i, (word, count) in enumerate(keywords[:15], 1):
                percentage = (count / total_occurrences * 100) if total_occurrences > 0 else 0
                bar_length = int(percentage / 2)
                bar = "█" * bar_length + "░" * (40 - bar_length)
                report += f"{i:2d}. {word:20s} : {count:4d} بار ({percentage:5.1f}%)\n"
                report += f"    {bar}\n\n"

            # تحلیل تنوع
            report += "━" * 65 + "\n"
            report += "🎯 تحلیل تنوع کلمات کلیدی:\n"
            report += "━" * 65 + "\n\n"

            if len(keywords) > 15:
                report += "✅ تنوع کلمات کلیدی عالی است (بیش از 15 کلمه کلیدی منحصربفرد)\n"
            elif len(keywords) > 10:
                report += "✅ تنوع کلمات کلیدی خوب است\n"
            elif len(keywords) > 5:
                report += "⚠️ تنوع کلمات کلیدی متوسط است (توصیه: محتوای متنوع‌تری تولید کنید)\n"
            else:
                report += "❌ تنوع کلمات کلیدی کم است (توصیه: موضوعات بیشتری را پوشش دهید)\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل کلمات کلیدی با موفقیت انجام شد", "red")
        self.log("✅ تحلیل کلمات کلیدی انجام شد")

    def analyze_headings(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#e67e22",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_content(data)
        headings = analysis.get('headings', {})

        report = "📑 گزارش تحلیل ساختار تیترها\n"
        report += "═" * 65 + "\n\n"

        total_headings = 0
        for level in range(1, 7):
            count = headings.get(f'h{level}_count', 0)
            total_headings += count

        report += f"📊 کل تیترها در تمام صفحات: {total_headings:,}\n\n"
        report += "━" * 65 + "\n"
        report += "📈 توزیع تیترها بر اساس سطح:\n"
        report += "━" * 65 + "\n\n"

        for level in range(1, 7):
            count = headings.get(f'h{level}_count', 0)
            samples = headings.get(f'h{level}_samples', [])
            percentage = (count / total_headings * 100) if total_headings > 0 else 0
            report += f"📌 H{level}:\n"
            report += f"  • تعداد: {count:,} ({percentage:.1f}%)\n"
            if samples:
                report += f"  • نمونه‌ها: {', '.join(samples[:3])}\n"
            report += "\n"

        # بررسی سلسله مراتب
        report += "━" * 65 + "\n"
        report += "🎯 تحلیل سلسله مراتب تیترها:\n"
        report += "━" * 65 + "\n\n"

        h1_count = headings.get('h1_count', 0)
        if h1_count == 0:
            report += "❌ هیچ تیتر H1 یافت نشد (مشکل جدی سئو!)\n"
            report += "  توصیه: هر صفحه باید دقیقاً یک تیتر H1 داشته باشد.\n"
        elif h1_count > 1:
            report += f"⚠️ {h1_count} تیتر H1 یافت شد (بیش از حد مجاز)\n"
            report += "  توصیه: فقط یک تیتر H1 در هر صفحه استفاده کنید.\n"
        else:
            report += "✅ ساختار H1 مناسب است (دقیقاً یک تیتر H1 در صفحه)\n"

        # بررسی توالی
        has_h2 = headings.get('h2_count', 0) > 0
        has_h3 = headings.get('h3_count', 0) > 0
        has_h4 = headings.get('h4_count', 0) > 0

        if has_h3 and not has_h2:
            report += "⚠️ تیتر H3 بدون تیتر H2 والد یافت شد\n"
            report += "  توصیه: قبل از استفاده از H3، حتماً از H2 استفاده کنید.\n"

        if has_h4 and not has_h3:
            report += "⚠️ تیتر H4 بدون تیتر H3 والد یافت شد\n"
            report += "  توصیه: سلسله مراتب تیترها را رعایت کنید.\n"

        if h1_count == 1 and has_h2 and not (has_h3 and not has_h2) and not (has_h4 and not has_h3):
            report += "\n✅ سلسله مراتب تیترها به درستی رعایت شده است!\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل تیترها با موفقیت انجام شد", "red")
        self.log("✅ تحلیل تیترها انجام شد")

    def analyze_language(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        result_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        result_frame.pack(fill="both", expand=True, padx=25, pady=25)

        result_text = ctk.CTkTextbox(
            result_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#f39c12",
            border_width=2
        )
        result_text.pack(fill="both", expand=True, padx=25, pady=25)

        analysis = analyze_content(data)
        language = analysis.get('language', {})

        report = "🌍 گزارش تحلیل زبان و نوع سایت\n"
        report += "═" * 65 + "\n\n"

        primary_lang = language.get('primary', 'unknown')
        distribution = language.get('distribution', {})

        # ترجمه زبان
        lang_names = {
            'fa': '🇮🇷 فارسی',
            'en': '🇬🇧 انگلیسی',
            'unknown': '❓ نامشخص'
        }

        report += f"📊 زبان اصلی محتوا: {lang_names.get(primary_lang, primary_lang)}\n\n"
        report += "━" * 65 + "\n"
        report += "📈 توزیع زبان در صفحات:\n"
        report += "━" * 65 + "\n\n"

        total_pages = len(data)
        for lang_code, count in distribution.items():
            percentage = (count / total_pages) * 100
            lang_name = lang_names.get(lang_code, lang_code)
            bar_length = int(percentage / 2)
            bar = "█" * bar_length + "░" * (40 - bar_length)
            report += f"{lang_name}: {count} صفحه ({percentage:5.1f}%)\n"
            report += f"{bar}\n\n"

        # تشخیص نوع سایت
        report += "━" * 65 + "\n"
        report += "🏷️ انواع سایت تشخیص داده شده:\n"
        report += "━" * 65 + "\n\n"

        site_types = {}
        for page in data:
            content = page.get('content', {})
            site_type = content.get('site_type', 'عمومی')
            site_types[site_type] = site_types.get(site_type, 0) + 1

        for site_type, count in site_types.items():
            percentage = (count / total_pages) * 100
            report += f"• {site_type}: {count} صفحه ({percentage:.1f}%)\n"

        # پیشنهادات بر اساس زبان
        report += "\n━" * 65 + "\n"
        report += "💡 پیشنهادات تخصصی:\n"
        report += "━" * 65 + "\n\n"

        if primary_lang == 'fa':
            report += "🇮🇷 محتوای فارسی - پیشنهادات:\n"
            report += "  - ✅ استفاده از اعراب صحیح در کلمات مهم\n"
            report += "  - 📏 رعایت فاصله و نیم‌فاصله در نوشته‌ها\n"
            report += "  - 🔤 استفاده از فونت‌های فارسی استاندارد (B Nazanin, Vazir, IRANSans)\n"
            report += "  - 🌐 افزودن متا تگ‌های زبان فارسی برای سئوی بهتر\n"
        elif primary_lang == 'en':
            report += "🇬🇧 English content - recommendations:\n"
            report += "  - ✅ Proper grammar and spelling checks\n"
            report += "  - 🎯 Use of appropriate terminology for your audience\n"
            report += "  - 🌍 Consider adding hreflang tags for international SEO\n"
            report += "  - 📱 Ensure responsive design for mobile users\n"
        else:
            report += "❓ زبان نامشخص - توصیه‌ها:\n"
            report += "  - 🔍 بررسی دقیق‌تر محتوا برای تشخیص زبان اصلی\n"
            report += "  - 🌐 افزودن تگ <html lang='...'> برای مشخص کردن زبان صفحه\n"
            report += "  - 📝 استفاده از متا تگ‌های زبان‌بندی‌شده\n"

        result_text.insert("1.0", report)
        result_text.configure(state="disabled")

        self.update_status("✅ تحلیل زبان با موفقیت انجام شد", "red")
        self.log("✅ تحلیل زبان انجام شد")

    def show_content_chart(self):
        data = load_data()
        if not data:
            messagebox.showwarning("هشدار", "داده‌ای برای تحلیل وجود ندارد.\nلطفاً ابتدا یک وبسایت را کراول کنید.")
            return

        analysis = analyze_content(data)
        fig = plot_content_analysis(analysis)

        if fig is None:
            messagebox.showerror("خطا", "نمودار محتوایی قابل تولید نیست.")
            return

        for widget in self.display_content.winfo_children():
            widget.destroy()

        canvas = FigureCanvasTkAgg(fig, master=self.display_content)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=20, pady=20)

        self.update_status("نمودار محتوایی نمایش داده شد", "red")
        self.log("✅ نمودار تحلیل محتوایی نمایش داده شد")

    # ==================== توابع عمومی (کامل) ====================
    def refresh_data(self):
        data = load_data()
        if data:
            self.update_status(f"داده‌ها بروزرسانی شدند: {len(data)} صفحه", "green")
            self.update_page_count(len(data))
            messagebox.showinfo("بروزرسانی", f"✅ داده‌ها با موفقیت بروزرسانی شدند.\n📊 تعداد صفحات: {len(data)}")
            self.log(f"✅ داده‌ها بروزرسانی شدند: {len(data)} صفحه")
        else:
            self.update_status("داده‌ای یافت نشد", "yellow")
            self.update_page_count(0)
            messagebox.showinfo("بروزرسانی", "⚠️ داده‌ای برای نمایش یافت نشد.")
            self.log("⚠️ بروزرسانی داده: فایل داده یافت نشد")

    def start_crawl(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("هشدار", "⚠️ لطفاً یک آدرس وبسایت وارد کنید.")
            return

        self.crawl_button.configure(state="disabled")
        self.update_status("در حال کراول...", "yellow")
        self.log(f"🚀 شروع کراول برای: {url}")

        thread = threading.Thread(target=self.run_crawler, args=(url,))
        thread.daemon = True
        thread.start()

    def run_crawler(self, url):
        try:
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
            self.log(f"⚙️ اجرای دستور: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                timeout=60,
                encoding='utf-8',
                errors='ignore'
            )

            self.log(f"📊 دستور با کد {result.returncode} تکمیل شد")

            if result.returncode == 0:
                time.sleep(2)
                data_file = PROJECT_ROOT / "output" / "data.json"

                if data_file.exists():
                    try:
                        with open(data_file, "r", encoding="utf-8") as f:
                            content = f.read().strip()
                            if content:
                                self.after(0, lambda: self.on_crawl_success(url))
                            else:
                                self.after(0, lambda: self.on_crawl_error("فایل داده خالی است"))
                    except:
                        self.after(0, lambda: self.on_crawl_error("خطا در خواندن فایل داده"))
                else:
                    error_msg = "فایل داده ایجاد نشد"
                    self.log(f"❌ {error_msg}")
                    if result.stderr:
                        self.log(f"❌ خطا:\n{result.stderr[:300]}")
                    self.after(0, lambda: self.on_crawl_error(error_msg))
            else:
                error_msg = f"کراولر با کد {result.returncode} خاتمه یافت"
                if result.stderr:
                    error_msg += f"\n{result.stderr[:200]}"
                self.log(f"❌ {error_msg}")
                self.after(0, lambda: self.on_crawl_error(error_msg))

        except subprocess.TimeoutExpired:
            self.after(0, lambda: self.on_crawl_error("زمان کراول به پایان رسید (60 ثانیه)"))
        except Exception as e:
            error_msg = f"خطای غیرمنتظره: {str(e)}"
            self.log(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            self.after(0, lambda: self.on_crawl_error(error_msg))

    def on_crawl_success(self, url):
        self.crawl_button.configure(state="normal")
        self.update_status(f"✅ کراول کامل شد: {url}", "green")
        self.log(f"✅ کراول با موفقیت تکمیل شد: {url}")

        data = load_data()
        if data:
            self.update_page_count(len(data))
            message = f"✅ کراول {url} با موفقیت انجام شد.\n"
            message += f"📊 تعداد صفحات: {len(data)}\n"
            if data:
                last_page = data[-1]
                title = last_page.get('basic_info', {}).get('title', last_page.get('title', 'بدون عنوان'))
                message += f"📄 آخرین عنوان: {title[:50]}..."
            messagebox.showinfo("✅ موفقیت", message)
        else:
            messagebox.showinfo("✅ تکمیل", f"✅ کراول {url} تکمیل شد.")

    def on_crawl_error(self, error_msg):
        self.crawl_button.configure(state="normal")
        self.update_status(f"❌ خطا: {error_msg}", "red")
        self.log(f"❌ کراول ناموفق: {error_msg}")
        messagebox.showerror("❌ خطا", f"❌ کراول ناموفق بود:\n{error_msg}")

    def save_analysis(self):
        data = load_data()
        if not data:
            messagebox.showerror("❌ خطا", "❌ داده‌ای برای ذخیره وجود ندارد.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("📄 فایل متنی", "*.txt"), ("📁 همه فایل‌ها", "*.*")],
            initialfile="تحلیل_وب.txt"
        )

        if not file_path:
            return

        try:
            report = self.generate_full_report_text()
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(report)

            messagebox.showinfo("✅ موفقیت", f"✅ تحلیل ذخیره شد:\n{file_path}")
            self.log(f"✅ تحلیل ذخیره شد: {file_path}")
            self.update_status("✅ تحلیل ذخیره شد", "green")
        except Exception as e:
            messagebox.showerror("❌ خطا", f"❌ ذخیره فایل ناموفق بود:\n{str(e)}")
            self.log(f"❌ خطا در ذخیره تحلیل: {str(e)}")

    def clear_data(self):
        result = messagebox.askyesno("🧹 پاکسازی", "⚠️ آیا از پاکسازی همه داده‌ها مطمئن هستید؟")
        if result:
            try:
                data_file = PROJECT_ROOT / "output" / "data.json"
                if data_file.exists():
                    data_file.unlink()
                    self.update_status("✅ داده‌ها پاکسازی شدند", "yellow")
                    self.update_page_count(0)
                    self.log("✅ داده‌ها پاکسازی شدند")
                    messagebox.showinfo("✅ پاکسازی", "✅ همه داده‌ها با موفقیت پاکسازی شدند.")
                else:
                    messagebox.showinfo("ℹ️ پاکسازی", "⚠️ فایل داده‌ای برای پاکسازی وجود ندارد.")
            except Exception as e:
                messagebox.showerror("❌ خطا", f"❌ خطا در پاکسازی داده‌ها:\n{str(e)}")
                self.log(f"❌ خطا در پاکسازی داده: {str(e)}")

    def generate_full_report(self):
        data = load_data()
        if not data:
            messagebox.showwarning("⚠️ هشدار", "⚠️ داده‌ای برای گزارش وجود ندارد.")
            return

        report = self.generate_full_report_text()

        for widget in self.display_content.winfo_children():
            widget.destroy()

        report_frame = ctk.CTkFrame(self.display_content, fg_color="#2c3e50", corner_radius=15)
        report_frame.pack(fill="both", expand=True, padx=25, pady=25)

        report_text = ctk.CTkTextbox(
            report_frame,
            font=("B Nazanin", 18, "bold"),
            wrap="word",
            fg_color="#2c3e50",
            text_color="#ecf0f1",
            border_color="#9b59b6",
            border_width=2
        )
        report_text.pack(fill="both", expand=True, padx=25, pady=25)

        report_text.insert("1.0", report)
        report_text.configure(state="disabled")

        self.update_status("✅ گزارش کامل تولید شد", "green")
        self.log("✅ گزارش کامل تولید شد")

    def show_help(self):
        help_text = """
📚 راهنمای تحلیلگر وب

🔍 نحوه استفاده:
1. آدرس وبسایت را در فیلد جستجو وارد کنید
2. برای کپی/چسباندن از دکمه‌های کنار فیلد استفاده کنید
3. روی دکمه 'شروع کراول' کلیک کنید
4. پس از اتمام کراول، از دکمه‌های تحلیل استفاده کنید

🏗️ تحلیل ساختاری:
• تحلیل تگ‌های HTML: بررسی تگ‌های استفاده شده
• تحلیل ساختار DOM: بررسی عمق و ساختار درخت DOM
• تحلیل لینک‌ها: بررسی انواع لینک‌های صفحه
• تحلیل منابع: بررسی تصاویر، اسکریپت‌ها و استایل‌ها
• نمودار ساختاری: نمایش گرافیکی تحلیل ساختاری

📝 تحلیل محتوایی:
• آمار متن: تعداد کاراکترها، کلمات، جملات و پاراگراف‌ها
• تحلیل خوانایی: بررسی سطح خوانایی متن
• کلمات کلیدی: استخراج کلمات پرتکرار
• تحلیل تیترها: بررسی سلسله مراتب تیترها
• تحلیل زبان: تشخیص زبان و نوع سایت

⚙️ عملیات عمومی:
• بارگذاری داده: بارگذاری مجدد داده‌های ذخیره شده
• ذخیره تحلیل: ذخیره گزارش تحلیل در فایل متنی
• خروجی JSON: ذخیره داده‌های خام در فایل JSON
• پاکسازی داده: حذف همه داده‌های ذخیره شده
• گزارش کامل: تولید گزارش کامل از همه تحلیل‌ها

📞 پشتیبانی:
• برای گزارش مشکلات با تیم توسعه تماس بگیرید
• پیشنهادات خود را با ما در میان بگذارید
"""
        messagebox.showinfo("❓ راهنمای برنامه", help_text)
        self.log("راهنمای برنامه نمایش داده شد")

    def generate_full_report_text(self):
        """تولید متن گزارش کامل"""
        data = load_data()
        if not data:
            return "⚠️ داده‌ای برای گزارش وجود ندارد."

        structural_analysis = analyze_structural(data)
        content_analysis = analyze_content(data)

        report = "📋 گزارش کامل تحلیل وب\n"
        report += "=" * 60 + "\n"
        report += f"📅 تاریخ تولید: {time.strftime('%Y/%m/%d %H:%M:%S')}\n"
        report += f"📊 تعداد صفحات تحلیل شده: {len(data)}\n"
        report += "=" * 60 + "\n"

        # اطلاعات کلی
        report += "\n📊 اطلاعات کلی\n"
        report += "-" * 50 + "\n"

        for i, page in enumerate(data, 1):
            report += f"\n📄 صفحه {i}:\n"

            # عنوان از basic_info یا مستقیم
            basic_info = page.get('basic_info', {})
            title = basic_info.get('title', page.get('title', 'بدون عنوان'))
            url = basic_info.get('url', page.get('url', 'N/A'))
            status = basic_info.get('status_code', page.get('status_code', 'N/A'))

            report += f"  • 🔗 آدرس: {url}\n"
            report += f"  • 📝 عنوان: {title}\n"
            report += f"  • 📊 وضعیت: {status}\n"

            # زبان و نوع سایت از content
            content = page.get('content', {})
            lang = content.get('language', 'نامشخص')
            site_type = content.get('site_type', 'عمومی')

            report += f"  • 🌍 زبان: {lang}\n"
            report += f"  • 🏷️ نوع سایت: {site_type}\n"

        # تحلیل ساختاری
        report += "\n\n🏗️ تحلیل ساختاری\n"
        report += "-" * 50 + "\n"

        tags = structural_analysis.get('tags', {})
        if tags:
            report += f"\n🧱 تگ‌های HTML:\n"
            report += f"  • 🔢 تعداد انواع تگ: {len(tags)}\n"
            report += f"  • 📈 کل تگ‌ها: {sum(tags.values()):,}\n"
            report += f"  • 🏆 تگ‌های پرتکرار: {', '.join(list(tags.keys())[:5])}\n"

        dom = structural_analysis.get('dom', {})
        if dom:
            report += f"\n🌳 ساختار DOM:\n"
            report += f"  • 📏 حداکثر عمق: {dom.get('depth', 0)}\n"

        links = structural_analysis.get('links', {})
        if links:
            report += f"\n🔗 لینک‌ها:\n"
            report += f"  • 🔗 داخلی: {links.get('internal_links', 0):,}\n"
            report += f"  • 🌐 خارجی: {links.get('external_links', 0):,}\n"
            report += f"  • 🚫 Nofollow: {links.get('nofollow_links', 0):,}\n"
            report += f"  • ❌ شکسته: {links.get('broken_links', 0):,}\n"

        # تحلیل محتوایی
        report += "\n\n📝 تحلیل محتوایی\n"
        report += "-" * 50 + "\n"

        text_stats = content_analysis.get('text_stats', {})
        if text_stats:
            report += f"\n📊 آمار متن:\n"
            report += f"  • 🔤 کاراکترها: {text_stats.get('text_length', 0):,.0f}\n"
            report += f"  • 📝 کلمات: {text_stats.get('word_count', 0):,.1f}\n"
            report += f"  • 🎯 کلمات منحصربفرد: {text_stats.get('unique_word_count', 0):,.1f}\n"
            report += f"  • 📖 جملات: {text_stats.get('sentence_count', 0):,.1f}\n"
            report += f"  • 📑 پاراگراف‌ها: {text_stats.get('paragraph_count', 0):,.1f}\n"

        readability = content_analysis.get('readability', {}).get('average', 0)
        report += f"\n📖 خوانایی:\n"
        report += f"  • 📊 امتیاز: {readability:.1f}/100\n"

        if readability >= 80:
            report += f"  • 🌟 سطح: بسیار آسان\n"
        elif readability >= 60:
            report += f"  • ✅ سطح: آسان\n"
        elif readability >= 40:
            report += f"  • 📊 سطح: متوسط\n"
        elif readability >= 20:
            report += f"  • ⚠️ سطح: سخت\n"
        else:
            report += f"  • ❌ سطح: بسیار سخت\n"

        keywords = content_analysis.get('keywords', {}).get('top', [])
        if keywords:
            report += f"\n🔑 کلمات کلیدی:\n"
            for i, (word, count) in enumerate(keywords[:10], 1):
                report += f"  {i:2d}. {word}: {count} بار\n"

        language = content_analysis.get('language', {})
        if language:
            report += f"\n🌍 زبان:\n"
            report += f"  • 🎯 زبان اصلی: {language.get('primary', 'نامشخص')}\n"

        report += "\n" + "=" * 60 + "\n"
        report += "✨ گزارش تولید شده توسط تحلیلگر وب پیشرفته ✨\n"

        return report


# ======================
# اجرای برنامه
# ======================

if __name__ == "__main__":
    print("🚀 در حال راه‌اندازی تحلیلگر وب...")

    # نصب pyperclip اگر وجود ندارد
    try:
        import pyperclip
    except ImportError:
        print("📦 در حال نصب pyperclip...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyperclip"])
        import pyperclip

    app = App()
    app.mainloop()