# spider.py - کراولر پیشرفته با ساختار صحیح
import scrapy
import json
import chardet
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlparse
from datetime import datetime


# =====================
# توابع کمکی
# =====================

def safe_detect_language(text: str) -> str:
    """تشخیص زبان متن"""
    if not text or not isinstance(text, str):
        return "unknown"
    if re.search(r"[آ-ی]", text):
        return "fa"
    if re.search(r"[a-zA-Z]", text):
        return "en"
    return "unknown"


def clean_text(text: str) -> str:
    """پاکسازی متن"""
    if not text:
        return ""
    text = ' '.join(text.split())
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def calculate_readability(text: str) -> float:
    """محاسبه خوانایی متن"""
    if not text:
        return 50.0
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    if not sentences:
        return 50.0
    words = text.split()
    if not words:
        return 50.0
    syllables = 0
    for word in words:
        if re.search(r'[a-zA-Z]', word):
            word = word.lower()
            if len(word) <= 3:
                syllables += 1
            else:
                syllables += len(re.findall(r'[aeiouy]+', word))
        else:
            syllables += len([c for c in word if c.isalpha()])
    avg_sentence_length = len(words) / len(sentences)
    avg_syllables_per_word = syllables / len(words)
    readability = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
    return max(0, min(100, readability))


# =====================
# کلیدواژه‌های تشخیص نوع سایت
# =====================

SITE_KEYWORDS = {
    "آموزشی": ["دانشگاه", "آموزش", "دانشجو", "پژوهش", "faculty", "course", "learning", "درس", "مدرسه"],
    "خبری": ["خبر", "گزارش", "breaking", "news", "اخبار", "روزنامه", "تیتر", "گزارشگر"],
    "فروشگاهی": ["خرید", "قیمت", "سبد", "cart", "shop", "فروشگاه", "محصول", "تخفیف", "کالا"],
    "شرکتی": ["شرکت", "درباره ما", "services", "company", "about", "خدمات", "تماس", "پروژه"],
    "وبلاگ": ["وبلاگ", "مقاله", "نوشته", "blog", "post", "مقاله", "نویسنده", "کامنت"],
    "خدماتی": ["خدمات", "سرویس", "service", "پشتیبانی", "support", "رزرو", "نوبت"],
    "دانشگاهی": ["دانشگاه", "استاد", "تحصیل", "رشته", "ترم", "دانشکده", "پایان‌نامه"],
    "سازمانی": ["سازمان", "اداره", "دولت", "وزارت", "نهاد", "موسسه"],
}


class AdvancedWebSpider(scrapy.Spider):
    """کراولر پیشرفته برای تحلیل ساختاری و محتوایی وبسایت‌ها"""

    name = "advanced_web_spider"

    custom_settings = {
        "DEPTH_LIMIT": 2,
        "CLOSESPIDER_PAGECOUNT": 0,
        "LOG_LEVEL": "INFO",
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_TIMEOUT": 30,
        "DOWNLOAD_DELAY": 1,
        "COOKIES_ENABLED": False,
        "RETRY_ENABLED": True,
        "RETRY_TIMES": 2,
        "HTTPERROR_ALLOW_ALL": True,
        "CONCURRENT_REQUESTS": 1,
    }

    def __init__(self, url=None, domain=None, *args, **kwargs):
        super().__init__(*args, **kwargs)

        target_url = url or domain
        if not target_url:
            raise ValueError("url or domain parameter is required")

        if not target_url.startswith(("http://", "https://")):
            target_url = "https://" + target_url

        self.start_urls = [target_url]
        self.original_url = target_url

        try:
            parsed_url = urlparse(target_url)
            self.allowed_domains = [parsed_url.netloc]
            self.logger.info(f"🌐 Target domain: {parsed_url.netloc}")
        except Exception as e:
            self.logger.error(f"Error parsing URL: {e}")
            self.allowed_domains = []

        self.project_root = Path.cwd()
        self.output_dir = self.project_root / "output"
        self.output_dir.mkdir(exist_ok=True)
        self.output_file = self.output_dir / "data.json"

        self.logger.info(f"📁 Project root: {self.project_root}")
        self.logger.info(f"💾 Output file: {self.output_file}")

    def start_requests(self):
        """شروع درخواست‌ها"""
        for url in self.start_urls:
            self.logger.info(f"🚀 Starting advanced crawl for: {url}")
            yield scrapy.Request(
                url=url,
                callback=self.parse,
                errback=self.errback_handler,
                meta={
                    'download_timeout': 30,
                    'handle_httpstatus_all': True,
                    'start_time': datetime.now()
                }
            )

    def parse(self, response):
        """پردازش پیشرفته صفحه"""
        start_time = response.meta.get('start_time', datetime.now())
        process_time = (datetime.now() - start_time).total_seconds()

        self.logger.info(f"✅ Page fetched: {response.url}")
        self.logger.info(f"📊 Status: {response.status}, Size: {len(response.body)} bytes, Time: {process_time:.2f}s")

        try:
            detected = chardet.detect(response.body)
            encoding = detected.get("encoding") or "utf-8"

            try:
                html_content = response.body.decode(encoding, errors='replace')
            except:
                html_content = response.body.decode('utf-8', errors='replace')

            # استخراج اطلاعات
            title = self._extract_title(response)
            meta_info = self._extract_meta_tags(response)
            structure_info = self._analyze_structure(response, html_content)
            text_content = self._extract_text_content(response)
            full_text = text_content.get('full_text', '')
            content_analysis = self._analyze_content(full_text)
            links_info = self._analyze_links(response)
            resources_info = self._analyze_resources(response)
            seo_info = self._analyze_seo(response, html_content)

            # ساختار داده نهایی
            page_data = {
                "basic_info": {
                    "url": response.url,
                    "original_url": self.original_url,
                    "title": title,
                    "status_code": response.status,
                    "response_size_bytes": len(response.body),
                    "encoding": encoding,
                    "load_time_seconds": process_time,
                    "crawl_timestamp": datetime.now().isoformat(),
                },
                "structure": {
                    "html_tags": structure_info.get('tag_counts', {}),
                    "total_tags": structure_info.get('total_tags', 0),
                    "unique_tags": structure_info.get('unique_tags', 0),
                    "dom_depth": structure_info.get('dom_depth', 0),
                    "has_doctype": structure_info.get('has_doctype', False),
                    "html_version": structure_info.get('html_version', 'unknown'),
                    "has_html5": structure_info.get('has_html5', False),
                    "has_xmlns": structure_info.get('has_xmlns', False),
                },
                "content": {
                    "language": content_analysis.get('language', 'unknown'),
                    "site_type": content_analysis.get('site_type', 'عمومی'),
                    "text_length": len(full_text),
                    "word_count": content_analysis.get('word_count', 0),
                    "unique_word_count": content_analysis.get('unique_word_count', 0),
                    "sentence_count": content_analysis.get('sentence_count', 0),
                    "paragraph_count": text_content.get('paragraph_count', 0),
                    "heading_count": text_content.get('heading_count', 0),
                    "readability_score": content_analysis.get('readability_score', 50.0),
                    "keyword_density": content_analysis.get('keyword_density', {}),
                    "text_to_html_ratio": len(full_text) / max(len(response.body), 1),
                    "content_quality_score": content_analysis.get('content_quality_score', 0),
                },
                "headings": {
                    "h1_list": text_content.get('h1_list', []),
                    "h2_list": text_content.get('h2_list', []),
                    "h3_list": text_content.get('h3_list', []),
                    "h4_list": text_content.get('h4_list', []),
                    "h5_list": text_content.get('h5_list', []),
                    "h6_list": text_content.get('h6_list', []),
                    "total": text_content.get('heading_count', 0),
                    "hierarchy_quality": self._check_heading_hierarchy(text_content),
                },
                "paragraphs": {
                    "count": text_content.get('paragraph_count', 0),
                    "sample": text_content.get('paragraphs_sample', []),
                    "avg_length": text_content.get('avg_paragraph_length', 0),
                    "min_length": text_content.get('min_paragraph_length', 0),
                    "max_length": text_content.get('max_paragraph_length', 0),
                },
                "links": {
                    "total": links_info.get('total_links', 0),
                    "internal_links": links_info.get('internal_links', 0),
                    "external_links": links_info.get('external_links', 0),
                    "nofollow_links": links_info.get('nofollow_links', 0),
                    "broken_links": links_info.get('broken_links', 0),
                    "anchor_text_distribution": links_info.get('anchor_text_stats', {}),
                },
                "resources": {
                    "images": resources_info.get('images', []),
                    "scripts": resources_info.get('scripts', []),
                    "stylesheets": resources_info.get('stylesheets', []),
                    "iframes": resources_info.get('iframes', []),
                    "videos": resources_info.get('videos', []),
                    "audios": resources_info.get('audios', []),
                    "fonts": resources_info.get('fonts', []),
                },
                "seo": {
                    "meta_tags": meta_info,
                    "has_title": bool(title),
                    "title_length": len(title),
                    "has_meta_description": bool(meta_info.get('description')),
                    "meta_description_length": len(meta_info.get('description', '')),
                    "has_meta_keywords": bool(meta_info.get('keywords')),
                    "has_canonical": seo_info.get('has_canonical', False),
                    "has_robots_tag": seo_info.get('has_robots_tag', False),
                    "has_viewport": seo_info.get('has_viewport', False),
                    "has_schema": seo_info.get('has_schema', False),
                    "has_open_graph": seo_info.get('has_open_graph', False),
                    "has_twitter_cards": seo_info.get('has_twitter_cards', False),
                },
                "keywords": {
                    "top_keywords": content_analysis.get('top_keywords', []),
                    "keyword_suggestions": content_analysis.get('keyword_suggestions', []),
                    "topic_categories": content_analysis.get('topic_categories', []),
                },
                "quality_metrics": {
                    "structure_score": self._calculate_structure_score(structure_info),
                    "content_score": self._calculate_content_score(content_analysis),
                    "seo_score": self._calculate_seo_score(seo_info, title, meta_info),
                    "performance_score": self._calculate_performance_score(response, process_time),
                    "accessibility_score": self._calculate_accessibility_score(response),
                    "overall_score": 0,
                },
            }

            # محاسبه امتیاز کلی
            scores = page_data["quality_metrics"]
            overall_score = (
                    scores["structure_score"] * 0.2 +
                    scores["content_score"] * 0.3 +
                    scores["seo_score"] * 0.25 +
                    scores["performance_score"] * 0.15 +
                    scores["accessibility_score"] * 0.1
            )
            page_data["quality_metrics"]["overall_score"] = round(overall_score, 1)

            # ذخیره داده
            self._save_data(page_data)

            self.logger.info(f"💾 Advanced data saved for {response.url}")
            self.logger.info(
                f"📊 Scores - Structure: {scores['structure_score']}, Content: {scores['content_score']}, "
                f"SEO: {scores['seo_score']}, Overall: {overall_score:.1f}")

        except Exception as e:
            self.logger.error(f"❌ Error parsing page {response.url}: {e}")
            import traceback
            self.logger.error(traceback.format_exc())

            error_data = {
                "url": response.url,
                "error": str(e),
                "status_code": response.status,
                "crawl_timestamp": datetime.now().isoformat(),
            }
            self._save_data(error_data)

    # =====================
    # متدهای استخراج اطلاعات
    # =====================

    def _extract_title(self, response):
        """استخراج عنوان صفحه"""
        title = response.css('title::text').get()
        if not title:
            title = response.css('h1::text').get() or ""
        return clean_text(title)

    def _extract_meta_tags(self, response):
        """استخراج متا تگ‌ها"""
        meta_info = {
            'description': '',
            'keywords': '',
            'author': '',
            'viewport': '',
            'robots': '',
            'canonical': response.css('link[rel="canonical"]::attr(href)').get() or '',
        }

        for meta in response.css('meta'):
            name = meta.attrib.get('name', meta.attrib.get('property', ''))
            content = meta.attrib.get('content', '')

            if name and content:
                name_lower = name.lower()
                if 'description' in name_lower:
                    meta_info['description'] = content
                elif 'keywords' in name_lower:
                    meta_info['keywords'] = content
                elif 'author' in name_lower:
                    meta_info['author'] = content
                elif 'viewport' in name_lower:
                    meta_info['viewport'] = content
                elif 'robots' in name_lower:
                    meta_info['robots'] = content

        return meta_info

    def _analyze_structure(self, response, html_content):
        """تحلیل ساختار HTML - بدون خطای ::path"""
        tag_counts = {}
        for tag in ['div', 'span', 'p', 'a', 'img', 'ul', 'ol', 'li', 'table', 'form',
                    'input', 'button', 'header', 'footer', 'nav', 'main', 'article', 'section', 'aside']:
            count = len(response.css(tag))
            if count > 0:
                tag_counts[tag] = count

        has_doctype = '<!DOCTYPE' in html_content[:100].upper()
        has_html5 = '<!DOCTYPE html>' in html_content[:100].upper()
        has_xmlns = 'xmlns=' in html_content[:500]

        # روش ایمن برای عمق DOM
        dom_depth = 0
        try:
            body_children = response.css('body > *')
            if body_children:
                max_nesting = 0
                for elem in body_children[:50]:
                    parents = elem.xpath('count(ancestor::*)').get()
                    if parents:
                        depth = int(float(parents))
                        max_nesting = max(max_nesting, depth)
                dom_depth = max_nesting
        except:
            dom_depth = 0

        html_version = 'HTML5' if has_html5 else 'HTML4' if has_doctype else 'unknown'

        return {
            'tag_counts': tag_counts,
            'total_tags': sum(tag_counts.values()),
            'unique_tags': len(tag_counts),
            'dom_depth': dom_depth,
            'has_doctype': has_doctype,
            'html_version': html_version,
            'has_html5': has_html5,
            'has_xmlns': has_xmlns,
        }

    def _extract_text_content(self, response):
        """استخراج محتوای متنی - فقط از متن مرئی کاربر (بدون کدها)"""
        # تیترها
        headings = {}
        h_lists = {}
        for i in range(1, 7):
            tag = f'h{i}'
            elements = response.css(f'{tag}::text').getall()
            cleaned = [clean_text(e) for e in elements if clean_text(e)]
            if cleaned:
                headings[tag] = len(cleaned)
                h_lists[f'{tag}_list'] = cleaned

        # پاراگراف‌ها
        paragraphs = response.css('p::text').getall()
        cleaned_paragraphs = [clean_text(p) for p in paragraphs if clean_text(p)]

        # محاسبه آمار پاراگراف‌ها
        paragraph_lengths = [len(p) for p in cleaned_paragraphs]
        avg_paragraph_length = sum(paragraph_lengths) / len(paragraph_lengths) if paragraph_lengths else 0

        # ✅ استخراج فقط متن مرئی (بدون اسکریپت، استایل، کدها و تگ‌های فنی)
        visible_text_elements = response.xpath(
            '//body//*[not(self::script or self::style or self::noscript or self::code or self::pre or self::link or self::meta)]/text()'
        ).getall()

        # پاکسازی متن‌های مرئی
        cleaned_visible_text = []
        for text in visible_text_elements:
            cleaned = clean_text(text)
            if cleaned and len(cleaned) > 2:  # حداقل 3 کاراکتر
                cleaned_visible_text.append(cleaned)

        full_text = ' '.join(cleaned_visible_text)

        return {
            'h1_list': h_lists.get('h1_list', []),
            'h2_list': h_lists.get('h2_list', []),
            'h3_list': h_lists.get('h3_list', []),
            'h4_list': h_lists.get('h4_list', []),
            'h5_list': h_lists.get('h5_list', []),
            'h6_list': h_lists.get('h6_list', []),
            'heading_count': sum(headings.values()),
            'paragraphs_sample': cleaned_paragraphs[:10],
            'paragraph_count': len(cleaned_paragraphs),
            'avg_paragraph_length': avg_paragraph_length,
            'min_paragraph_length': min(paragraph_lengths) if paragraph_lengths else 0,
            'max_paragraph_length': max(paragraph_lengths) if paragraph_lengths else 0,
            'full_text': full_text,  # ✅ فقط متن مرئی کاربر
        }

    def _analyze_content(self, text):
        """تحلیل محتوای متنی"""
        if not text:
            return {
                'language': 'unknown',
                'word_count': 0,
                'unique_word_count': 0,
                'sentence_count': 0,
                'readability_score': 50.0,
                'keyword_density': {},
                'content_quality_score': 0,
                'top_keywords': [],
                'keyword_suggestions': [],
                'topic_categories': [],
                'site_type': 'عمومی',
            }

        language = safe_detect_language(text)
        words = self._extract_words(text)
        word_count = len(words)
        unique_word_count = len(set(words))
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentence_count = len(sentences)
        readability_score = calculate_readability(text)

        if words:
            word_counter = Counter(words)
            top_keywords = word_counter.most_common(20)
            keyword_density = {}
            total_words = len(words)
            for word, count in top_keywords[:10]:
                density = (count / total_words) * 100 if total_words > 0 else 0
                keyword_density[word] = round(density, 2)
        else:
            top_keywords = []
            keyword_density = {}

        site_type = self._detect_site_type(text.lower())
        keyword_suggestions = self._suggest_keywords(words, language)
        topic_categories = self._categorize_topics(words, language)
        content_quality_score = self._calculate_content_quality_score(
            word_count, unique_word_count, sentence_count, readability_score
        )

        return {
            'language': language,
            'word_count': word_count,
            'unique_word_count': unique_word_count,
            'sentence_count': sentence_count,
            'readability_score': round(readability_score, 1),
            'keyword_density': keyword_density,
            'content_quality_score': content_quality_score,
            'top_keywords': top_keywords,
            'keyword_suggestions': keyword_suggestions[:10],
            'topic_categories': topic_categories,
            'site_type': site_type,
        }

    def _extract_words(self, text):
        """استخراج کلمات از متن - با فیلتر کامل کلمات غیرمرتبط"""
        if not text or not isinstance(text, str):
            return []

        # ✅ حذف کدهای HTML/CSS/JS و کاراکترهای خاص
        # حذف تگ‌های HTML
        text = re.sub(r'<[^>]+>', ' ', text)
        # حذف کامنت‌های CSS/JS
        text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.DOTALL)
        text = re.sub(r'//.*?$', ' ', text, flags=re.MULTILINE)
        # حذف کدهای CSS
        text = re.sub(r'\{[^}]*\}', ' ', text)
        # حذف URLها و آدرس‌ها
        text = re.sub(r'https?://[^\s]+', ' ', text)
        text = re.sub(r'www\.[^\s]+', ' ', text)
        # حذف اعداد و کدهای عددی
        text = re.sub(r'\b\d+\b', ' ', text)
        # حذف کاراکترهای خاص
        text = re.sub(r'[^\w\sآ-ی]', ' ', text)

        # جدا کردن کلمات
        words = re.findall(r'\b\w+\b', text.lower())

        # ✅ لیست کامل کلمات غیرمرتبط (شامل کلمات فنی و کدها)
        stop_words = {
            # کلمات انگلیسی عمومی
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'any', 'can', 'had', 'her', 'was', 'one',
            'this', 'that', 'have', 'has', 'had', 'will', 'would', 'could', 'should', 'might', 'must',
            'about', 'after', 'again', 'also', 'been', 'before', 'being', 'below', 'between', 'both',
            'down', 'during', 'each', 'from', 'further', 'into', 'just', 'more', 'most', 'other', 'out',
            'over', 'own', 'same', 'some', 'such', 'than', 'then', 'there', 'these', 'they', 'this',
            'those', 'through', 'under', 'until', 'very', 'was', 'were', 'what', 'when', 'where', 'which',
            'while', 'who', 'whom', 'why', 'with', 'your', 'yours', 'yourself', 'function', 'var', 'let',
            'const', 'return', 'if', 'else', 'for', 'while', 'do', 'break', 'continue', 'switch', 'case',
            'default', 'class', 'new', 'this', 'object', 'array', 'string', 'number', 'boolean', 'date',
            'math', 'json', 'window', 'document', 'element', 'node', 'event', 'click', 'hover', 'focus',
            'blur', 'load', 'unload', 'error', 'ajax', 'http', 'https', 'url', 'uri', 'id', 'name', 'value',
            'type', 'style', 'script', 'noscript', 'meta', 'link', 'title', 'head', 'body', 'html', 'div',
            'span', 'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'table', 'tr', 'td', 'th',
            'form', 'input', 'button', 'select', 'option', 'textarea', 'label', 'img', 'a', 'br', 'hr',
            'code', 'pre', 'main', 'header', 'footer', 'nav', 'section', 'article', 'aside', 'figure',
            'figcaption', 'blockquote', 'cite', 'q', 'mark', 'small', 'strong', 'em', 'b', 'i', 'u', 's',
            'strike', 'sub', 'sup', 'small', 'big', 'font', 'base', 'basefont', 'frame', 'frameset',
            'noframes', 'iframe', 'applet', 'object', 'param', 'embed', 'video', 'audio', 'source', 'track',
            'canvas', 'svg', 'math', 'mi', 'mn', 'mo', 'ms', 'mtext', 'mrow', 'mfrac', 'msqrt', 'mroot',
            'true', 'false', 'null', 'undefined', 'NaN', 'Infinity', 'prototype', 'constructor', 'toString',
            'valueOf', 'hasOwnProperty', 'isPrototypeOf', 'propertyIsEnumerable', 'arguments', 'callee',
            'caller', 'length', 'index', 'input', 'match', 'replace', 'search', 'slice', 'split', 'substr',
            'substring', 'toLowerCase', 'toUpperCase', 'charAt', 'charCodeAt', 'fromCharCode', 'concat',
            'join', 'pop', 'push', 'reverse', 'shift', 'unshift', 'sort', 'splice', 'slice', 'filter',
            'map', 'reduce', 'reduceRight', 'forEach', 'some', 'every', 'indexOf', 'lastIndexOf',

            # کلمات فارسی عمومی
            'این', 'با', 'برای', 'که', 'از', 'به', 'را', 'در', 'و', 'یا', 'هم', 'یک', 'چه', 'تا', 'بی', 'ما',
            'تو', 'او', 'آن', 'این', 'ایشان', 'من', 'شما', 'آنها', 'اینجا', 'آنجا', 'کجا', 'چرا', 'چگونه',
            'کی', 'کدام', 'هر', 'همه', 'بعضی', 'چند', 'زیاد', 'کم', 'خیلی', 'بسیار', 'همین', 'همان', 'آنچه',
            'می', 'نمی', 'کرد', 'کند', 'کن', 'کنید', 'کنیم', 'کنم', 'کنی', 'شد', 'شود', 'شو', 'شوید', 'شویم',
            'شوم', 'شوی', 'است', 'بود', 'باشد', 'باش', 'باشید', 'باشیم', 'باشم', 'باشی', 'دارد', 'داشت',
            'داشته', 'دارم', 'داری', 'داریم', 'دارید', 'دارند', 'می‌شود', 'می‌شوم', 'می‌شوی', 'می‌شویم',
            'می‌شوید', 'می‌شوند', 'نمی‌شود', 'نمی‌شوم', 'نمی‌شوی', 'نمی‌شویم', 'نمی‌شوید', 'نمی‌شوند',

            # ✅ کلمات فنی و کدهای رایج
            'css', 'js', 'javascript', 'jquery', 'bootstrap', 'react', 'vue', 'angular', 'node', 'npm', 'git',
            'github', 'api', 'ajax', 'xml', 'json', 'html', 'xhtml', 'doctype', 'charset', 'utf', 'utf8',
            'iso', 'latin', 'png', 'jpg', 'jpeg', 'gif', 'svg', 'ico', 'css3', 'html5', 'responsive', 'mobile',
            'desktop', 'tablet', 'browser', 'chrome', 'firefox', 'safari', 'edge', 'ie', 'internet', 'explorer',
            'opera', 'webkit', 'moz', 'ms', 'o', 'vendor', 'prefix', 'gradient', 'transform', 'transition',
            'animation', 'keyframes', 'flex', 'grid', 'position', 'absolute', 'relative', 'fixed', 'static',
            'float', 'clear', 'display', 'block', 'inline', 'inline-block', 'none', 'visibility', 'hidden',
            'visible', 'opacity', 'z-index', 'margin', 'padding', 'border', 'width', 'height', 'min-width',
            'max-width', 'min-height', 'max-height', 'overflow', 'scroll', 'auto', 'hidden', 'visible',
            'background', 'color', 'font', 'size', 'family', 'weight', 'style', 'line-height', 'text-align',
            'vertical-align', 'cursor', 'pointer', 'default', 'help', 'move', 'wait', 'progress', 'not-allowed',
            'user-select', 'none', 'text', 'all', 'contain', 'content', 'box-sizing', 'border-box', 'content-box',
            'calc', 'vh', 'vw', 'rem', 'em', 'px', 'pt', 'pc', 'in', 'cm', 'mm', 'ex', 'ch', 'deg', 'rad',
            'grad', 'turn', 's', 'ms', 'hz', 'khz', 'dpi', 'dpcm', 'dppx', 'fr', 'q', 'vmin', 'vmax', 'cap',
            'ch', 'ic', 'lh', 'rlh', 'vi', 'vb', 'cqw', 'cqh', 'cqi', 'cqb', 'cqmin', 'cqmax', 'dpi', 'dpcm',
            'dppx', 'x', 'y', 'z', 'top', 'right', 'bottom', 'left', 'center', 'start', 'end', 'flex-start',
            'flex-end', 'space-between', 'space-around', 'space-evenly', 'stretch', 'baseline', 'first', 'last',
            'safe', 'unsafe', 'row', 'column', 'wrap', 'nowrap', 'wrap-reverse', 'reverse', 'normal', 'nowrap',
            'pre', 'pre-line', 'pre-wrap', 'break-word', 'keep-all', 'break-all', 'anywhere', 'clip', 'ellipsis',
            'fade', 'scale', 'rotate', 'skew', 'translate', 'matrix', 'perspective', 'backface-visibility',
            'transform-style', 'preserve-3d', 'flat', 'will-change', 'contain', 'layout', 'style', 'paint',
            'strict', 'content', 'size', 'inline-size', 'block-size', 'aspect-ratio', 'object-fit', 'cover',
            'contain', 'fill', 'none', 'scale-down', 'object-position', 'shape-outside', 'shape-margin',
            'shape-image-threshold', 'clip-path', 'mask', 'mask-image', 'mask-mode', 'mask-repeat', 'mask-position',
            'mask-clip', 'mask-origin', 'mask-size', 'mask-composite', 'mask-type', 'filter', 'blur', 'brightness',
            'contrast', 'drop-shadow', 'grayscale', 'hue-rotate', 'invert', 'opacity', 'saturate', 'sepia',
            'backdrop-filter', 'mix-blend-mode', 'isolation', 'isolate', 'blend-mode', 'normal', 'multiply',
            'screen', 'overlay', 'darken', 'lighten', 'color-dodge', 'color-burn', 'hard-light', 'soft-light',
            'difference', 'exclusion', 'hue', 'saturation', 'color', 'luminosity', 'counter-increment',
            'counter-reset', 'counter-set', 'quotes', 'content', 'attr', 'counter', 'open-quote', 'close-quote',
            'no-open-quote', 'no-close-quote', 'target', 'target-name', 'target-new', 'target-position',
            'page', 'size', 'marks', 'crop', 'cross', 'bleed', 'page-break-before', 'page-break-after',
            'page-break-inside', 'orphans', 'widows', 'columns', 'column-width', 'column-count', 'column-gap',
            'column-rule', 'column-rule-width', 'column-rule-style', 'column-rule-color', 'column-span',
            'column-fill', 'balance', 'balance-all', 'region-fragment', 'break', 'always', 'avoid', 'avoid-page',
            'page', 'avoid-column', 'column', 'avoid-region', 'region', 'flow-from', 'flow-into', 'element',
            'initial-letter', 'initial-letter-align', 'initial-letter-wrap', 'hanging-punctuation', 'hyphens',
            'line-break', 'overflow-wrap', 'tab-size', 'text-align-last', 'text-combine-upright', 'text-decoration',
            'text-decoration-line', 'text-decoration-style', 'text-decoration-color', 'text-decoration-thickness',
            'text-emphasis', 'text-emphasis-style', 'text-emphasis-color', 'text-emphasis-position', 'text-indent',
            'text-justify', 'text-orientation', 'text-overflow', 'text-rendering', 'text-shadow', 'text-transform',
            'text-underline-position', 'unicode-bidi', 'vertical-align', 'white-space', 'word-break', 'word-spacing',
            'writing-mode', 'direction', 'letter-spacing', 'font-kerning', 'font-feature-settings',
            'font-language-override',
            'font-optical-sizing', 'font-variant', 'font-variant-alternates', 'font-variant-caps',
            'font-variant-east-asian',
            'font-variant-ligatures', 'font-variant-numeric', 'font-variant-position', 'font-variation-settings',
            'font-stretch', 'font-display', 'src', 'local', 'format', 'woff', 'woff2', 'ttf', 'otf', 'eot',
            'svg', 'ascent-override', 'descent-override', 'line-gap-override', 'size-adjust', 'unicode-range',
            'supports', 'selector', 'env', 'min', 'max', 'clamp', 'toggle', 'attr', 'lang', 'dir', 'ltr', 'rtl',
            'auto', 'inherit', 'initial', 'unset', 'revert', 'revert-layer', 'all', 'color-scheme',
            'forced-color-adjust',
            'print-color-adjust', 'appearance', 'accent-color', 'caret-color', 'column-span', 'contain-intrinsic-size',
            'content-visibility', 'image-orientation', 'image-rendering', 'image-resolution', 'ime-mode',
            'input-security',
            'math-depth', 'math-shift', 'math-style', 'offset', 'offset-anchor', 'offset-distance', 'offset-path',
            'offset-position', 'offset-rotate', 'scroll-behavior', 'scroll-margin', 'scroll-margin-block',
            'scroll-margin-block-end', 'scroll-margin-block-start', 'scroll-margin-bottom', 'scroll-margin-inline',
            'scroll-margin-inline-end', 'scroll-margin-inline-start', 'scroll-margin-left', 'scroll-margin-right',
            'scroll-margin-top', 'scroll-padding', 'scroll-padding-block', 'scroll-padding-block-end',
            'scroll-padding-block-start', 'scroll-padding-bottom', 'scroll-padding-inline', 'scroll-padding-inline-end',
            'scroll-padding-inline-start', 'scroll-padding-left', 'scroll-padding-right', 'scroll-padding-top',
            'scroll-snap-align', 'scroll-snap-stop', 'scroll-snap-type', 'touch-action', 'user-select',
            'white-space-collapse',
            'word-boundary-detection', 'word-boundary-expansion', 'animation-delay', 'animation-direction',
            'animation-duration', 'animation-fill-mode', 'animation-iteration-count', 'animation-name',
            'animation-play-state', 'animation-timing-function', 'background-attachment', 'background-blend-mode',
            'background-clip', 'background-color', 'background-image', 'background-origin', 'background-position',
            'background-repeat', 'background-size', 'border-block', 'border-block-color', 'border-block-end',
            'border-block-end-color', 'border-block-end-style', 'border-block-end-width', 'border-block-start',
            'border-block-start-color', 'border-block-start-style', 'border-block-start-width', 'border-block-style',
            'border-block-width', 'border-bottom', 'border-bottom-color', 'border-bottom-left-radius',
            'border-bottom-right-radius', 'border-bottom-style', 'border-bottom-width', 'border-collapse',
            'border-color', 'border-end-end-radius', 'border-end-start-radius', 'border-image', 'border-image-outset',
            'border-image-repeat', 'border-image-slice', 'border-image-source', 'border-image-width', 'border-inline',
            'border-inline-color', 'border-inline-end', 'border-inline-end-color', 'border-inline-end-style',
            'border-inline-end-width', 'border-inline-start', 'border-inline-start-color', 'border-inline-start-style',
            'border-inline-start-width', 'border-inline-style', 'border-inline-width', 'border-left',
            'border-left-color',
            'border-left-style', 'border-left-width', 'border-radius', 'border-right', 'border-right-color',
            'border-right-style', 'border-right-width', 'border-spacing', 'border-start-end-radius',
            'border-start-start-radius', 'border-style', 'border-top', 'border-top-color', 'border-top-left-radius',
            'border-top-right-radius', 'border-top-style', 'border-top-width', 'border-width', 'bottom',
            'box-decoration-break', 'box-shadow', 'box-sizing', 'break-after', 'break-before', 'break-inside',
            'caption-side', 'caret-color', 'clear', 'clip', 'clip-path', 'color', 'column-count', 'column-fill',
            'column-gap', 'column-rule', 'column-rule-color', 'column-rule-style', 'column-rule-width', 'column-span',
            'column-width', 'columns', 'contain', 'content', 'counter-increment', 'counter-reset', 'cursor',
            'direction', 'display', 'empty-cells', 'filter', 'flex', 'flex-basis', 'flex-direction', 'flex-flow',
            'flex-grow', 'flex-shrink', 'flex-wrap', 'float', 'font', 'font-family', 'font-feature-settings',
            'font-kerning', 'font-language-override', 'font-size', 'font-size-adjust', 'font-stretch', 'font-style',
            'font-synthesis', 'font-variant', 'font-variant-caps', 'font-variant-east-asian', 'font-variant-ligatures',
            'font-variant-numeric', 'font-variant-position', 'font-weight', 'gap', 'grid', 'grid-area',
            'grid-auto-columns',
            'grid-auto-flow', 'grid-auto-rows', 'grid-column', 'grid-column-end', 'grid-column-gap',
            'grid-column-start',
            'grid-gap', 'grid-row', 'grid-row-end', 'grid-row-gap', 'grid-row-start', 'grid-template',
            'grid-template-areas',
            'grid-template-columns', 'grid-template-rows', 'hanging-punctuation', 'height', 'hyphens',
            'image-orientation',
            'image-rendering', 'image-resolution', 'ime-mode', 'initial-letter', 'initial-letter-align',
            'initial-letter-wrap',
            'inline-size', 'isolation', 'justify-content', 'justify-items', 'justify-self', 'left', 'letter-spacing',
            'line-break', 'line-height', 'list-style', 'list-style-image', 'list-style-position', 'list-style-type',
            'margin', 'margin-block', 'margin-block-end', 'margin-block-start', 'margin-bottom', 'margin-inline',
            'margin-inline-end', 'margin-inline-start', 'margin-left', 'margin-right', 'margin-top', 'mask',
            'mask-border', 'mask-border-mode', 'mask-border-outset', 'mask-border-repeat', 'mask-border-slice',
            'mask-border-source', 'mask-border-width', 'mask-clip', 'mask-composite', 'mask-image', 'mask-mode',
            'mask-origin', 'mask-position', 'mask-repeat', 'mask-size', 'mask-type', 'max-block-size', 'max-height',
            'max-inline-size', 'max-width', 'min-block-size', 'min-height', 'min-inline-size', 'min-width',
            'mix-blend-mode', 'object-fit', 'object-position', 'offset', 'offset-anchor', 'offset-distance',
            'offset-path', 'offset-position', 'offset-rotate', 'opacity', 'order', 'orphans', 'outline',
            'outline-color', 'outline-offset', 'outline-style', 'outline-width', 'overflow', 'overflow-anchor',
            'overflow-wrap', 'overflow-x', 'overflow-y', 'overscroll-behavior', 'overscroll-behavior-block',
            'overscroll-behavior-inline', 'overscroll-behavior-x', 'overscroll-behavior-y', 'padding',
            'padding-block', 'padding-block-end', 'padding-block-start', 'padding-bottom', 'padding-inline',
            'padding-inline-end', 'padding-inline-start', 'padding-left', 'padding-right', 'padding-top',
            'page-break-after', 'page-break-before', 'page-break-inside', 'paint-order', 'perspective',
            'perspective-origin', 'place-content', 'place-items', 'place-self', 'pointer-events', 'position',
            'quotes', 'resize', 'right', 'row-gap', 'ruby-align', 'ruby-merge', 'ruby-position', 'scroll-behavior',
            'scroll-margin', 'scroll-margin-block', 'scroll-margin-block-end', 'scroll-margin-block-start',
            'scroll-margin-bottom', 'scroll-margin-inline', 'scroll-margin-inline-end', 'scroll-margin-inline-start',
            'scroll-margin-left', 'scroll-margin-right', 'scroll-margin-top', 'scroll-padding', 'scroll-padding-block',
            'scroll-padding-block-end', 'scroll-padding-block-start', 'scroll-padding-bottom', 'scroll-padding-inline',
            'scroll-padding-inline-end', 'scroll-padding-inline-start', 'scroll-padding-left', 'scroll-padding-right',
            'scroll-padding-top', 'scroll-snap-align', 'scroll-snap-stop', 'scroll-snap-type', 'shape-image-threshold',
            'shape-margin', 'shape-outside', 'tab-size', 'table-layout', 'text-align', 'text-align-last',
            'text-combine-upright', 'text-decoration', 'text-decoration-color', 'text-decoration-line',
            'text-decoration-style', 'text-emphasis', 'text-emphasis-color', 'text-emphasis-position',
            'text-emphasis-style', 'text-indent', 'text-justify', 'text-orientation', 'text-overflow', 'text-rendering',
            'text-shadow', 'text-transform', 'text-underline-position', 'top', 'touch-action', 'transform',
            'transform-box', 'transform-origin', 'transform-style', 'transition', 'transition-delay',
            'transition-duration', 'transition-property', 'transition-timing-function', 'unicode-bidi', 'user-select',
            'vertical-align', 'visibility', 'white-space', 'widows', 'width', 'will-change', 'word-break',
            'word-spacing', 'word-wrap', 'writing-mode', 'z-index', 'zoom', 'alignment-baseline', 'baseline-shift',
            'clip-rule', 'color-interpolation', 'color-interpolation-filters', 'color-profile', 'color-rendering',
            'dominant-baseline', 'enable-background', 'fill', 'fill-opacity', 'fill-rule', 'flood-color',
            'flood-opacity', 'glyph-orientation-horizontal', 'glyph-orientation-vertical', 'image-rendering',
            'kerning', 'letter-spacing', 'lighting-color', 'marker-end', 'marker-mid', 'marker-start', 'mask',
            'opacity', 'overflow', 'pointer-events', 'shape-rendering', 'stop-color', 'stop-opacity', 'stroke',
            'stroke-dasharray', 'stroke-dashoffset', 'stroke-linecap', 'stroke-linejoin', 'stroke-miterlimit',
            'stroke-opacity', 'stroke-width', 'text-anchor', 'text-decoration', 'text-rendering', 'unicode-bidi',
            'vector-effect', 'visibility', 'word-spacing', 'writing-mode', 'xmlns', 'xmlns:xlink', 'xlink:href',
            'xlink:title', 'xlink:type', 'xlink:role', 'xlink:arcrole', 'xlink:show', 'xlink:actuate', 'xml:base',
            'xml:lang', 'xml:space', 'doctype', 'dtd', 'entity', 'notation', 'cdata', 'processing-instruction',
            'comment', 'element', 'attribute', 'namespace', 'prefix', 'local-name', 'qualified-name', 'uri',
            'iri', 'iri-reference', 'base-uri', 'default-namespace', 'unparsed-entity-uri', 'document-uri',
            'static-base-uri', 'current-dateTime', 'current-date', 'current-time', 'implicit-timezone',
            'environment-variable', 'available-environment-variables', 'resolve-uri', 'encode-for-uri',
            'iri-to-uri', 'escape-html-uri', 'contains', 'starts-with', 'ends-with', 'substring', 'string-length',
            'normalize-space', 'translate', 'upper-case', 'lower-case', 'matches', 'replace', 'tokenize',
            'resolve-QName', 'QName', 'local-name-from-QName', 'namespace-uri-from-QName', 'namespace-uri-for-prefix',
            'in-scope-prefixes', 'resolve-uri', 'true', 'false', 'not', 'boolean', 'number', 'string', 'data',
            'dateTime', 'date', 'time', 'duration', 'yearMonthDuration', 'dayTimeDuration', 'abs', 'ceiling',
            'floor', 'round', 'round-half-to-even', 'codepoints-to-string', 'string-to-codepoints', 'compare',
            'codepoint-equal', 'concat', 'string-join', 'substring-before', 'substring-after', 'unordered',
            'distinct-values', 'empty', 'exists', 'index-of', 'remove', 'insert-before', 'reverse', 'subsequence',
            'unordered', 'zero-or-one', 'one-or-more', 'exactly-one', 'deep-equal', 'count', 'id', 'idref',
            'doc', 'doc-available', 'collection', 'uri-collection', 'xml-doc', 'parse-xml', 'parse-xml-fragment',
            'serialize', 'trace', 'error', 'assert', 'random-number-generator', 'apply', 'function-lookup',
            'function-name', 'function-arity', 'for-each', 'filter', 'fold-left', 'fold-right', 'for-each-pair',
            'analyse-string', 'match', 'replace', 'tokenize', 'innermost', 'outermost', 'snapshot', 'transform',
            'xpath-default-namespace', 'default-collation', 'boundary-space', 'construction', 'ordering',
            'empty-sequence', 'copy-namespaces', 'decimal-format', 'schema-attribute', 'schema-element', 'element',
            'attribute', 'namespace-node', 'text', 'comment', 'processing-instruction', 'document-node', 'item',
            'node', 'atomic', 'xs:anyAtomicType', 'xs:untypedAtomic', 'xs:string', 'xs:boolean', 'xs:decimal',
            'xs:float', 'xs:double', 'xs:duration', 'xs:dateTime', 'xs:time', 'xs:date', 'xs:gYearMonth',
            'xs:gYear', 'xs:gMonthDay', 'xs:gDay', 'xs:gMonth', 'xs:hexBinary', 'xs:base64Binary', 'xs:anyURI',
            'xs:QName', 'xs:NOTATION', 'xs:normalizedString', 'xs:token', 'xs:language', 'xs:NMTOKEN',
            'xs:NMTOKENS', 'xs:Name', 'xs:NCName', 'xs:ID', 'xs:IDREF', 'xs:IDREFS', 'xs:ENTITY', 'xs:ENTITIES',
            'xs:integer', 'xs:nonPositiveInteger', 'xs:negativeInteger', 'xs:long', 'xs:int', 'xs:short',
            'xs:byte', 'xs:nonNegativeInteger', 'xs:unsignedLong', 'xs:unsignedInt', 'xs:unsignedShort',
            'xs:unsignedByte', 'xs:positiveInteger', 'local', 'map', 'array', 'lookup', 'get', 'put', 'remove',
            'contains', 'size', 'keys', 'members', 'for-each', 'filter', 'fold-left', 'fold-right', 'for-each-pair',
            'head', 'tail', 'append', 'remove', 'insert-before', 'reverse', 'subarray', 'join', 'flatten',
            'for-each-member', 'filter-member', 'fold-left-member', 'fold-right-member', 'for-each-pair-member',
            'moved', 'removed', 'deleted', 'added', 'updated', 'modified', 'created', 'initialized', 'destroyed',
            'started', 'stopped', 'paused', 'resumed', 'completed', 'failed', 'success', 'error', 'warning',
            'info', 'debug', 'log', 'trace', 'profile', 'benchmark', 'test', 'mock', 'stub', 'spy', 'fake',
            'dummy', 'proxy', 'adapter', 'bridge', 'composite', 'decorator', 'facade', 'flyweight', 'proxy',
            'chain', 'command', 'interpreter', 'iterator', 'mediator', 'memento', 'observer', 'state', 'strategy',
            'template', 'visitor', 'singleton', 'factory', 'builder', 'prototype', 'abstract', 'concrete',
            'interface', 'implementation', 'abstraction', 'realization', 'dependency', 'association', 'aggregation',
            'composition', 'inheritance', 'polymorphism', 'encapsulation', 'abstraction', 'cohesion', 'coupling',
            'solid', 'dry', 'kiss', 'yagni', 'grasp', 'design', 'pattern', 'anti-pattern', 'code', 'smell',
            'refactor', 'restructure', 'reorganize', 'rewrite', 'redesign', 'reimplement', 'reengineer',
            'modernize', 'migrate', 'upgrade', 'downgrade', 'patch', 'fix', 'bug', 'defect', 'issue', 'ticket',
            'task', 'story', 'epic', 'sprint', 'scrum', 'kanban', 'agile', 'waterfall', 'spiral', 'v-model',
            'prototype', 'incremental', 'iterative', 'evolutionary', 'adaptive', 'predictive', 'plan-driven',
            'change-driven', 'value-driven', 'risk-driven', 'quality-driven', 'process-driven', 'people-driven',
            'tool-driven', 'methodology', 'framework', 'library', 'sdk', 'api', 'gui', 'cli', 'web', 'mobile',
            'desktop', 'server', 'client', 'frontend', 'backend', 'fullstack', 'devops', 'mlops', 'aiops',
            'cloud', 'edge', 'fog', 'iot', 'bigdata', 'analytics', 'visualization', 'dashboard', 'report',
            'chart', 'graph', 'plot', 'diagram', 'map', 'tree', 'network', 'graph', 'matrix', 'table', 'list',
            'grid', 'form', 'dialog', 'modal', 'popup', 'tooltip', 'notification', 'alert', 'message', 'toast',
            'snackbar', 'banner', 'card', 'tile', 'panel', 'section', 'container', 'wrapper', 'layout', 'grid',
            'flex', 'stack', 'flow', 'box', 'group', 'cluster', 'bundle', 'package', 'module', 'component',
            'widget', 'control', 'element', 'node', 'vertex', 'edge', 'link', 'connection', 'relationship',
            'association', 'dependency', 'inheritance', 'realization', 'aggregation', 'composition', 'use',
            'include', 'extend', 'generalize', 'specialize', 'realize', 'implement', 'deploy', 'install',
            'configure', 'setup', 'initialize', 'start', 'run', 'execute', 'invoke', 'call', 'return', 'yield',
            'throw', 'catch', 'finally', 'try', 'except', 'else', 'finally', 'with', 'as', 'import', 'from',
            'export', 'default', 'await', 'async', 'yield', 'generator', 'iterator', 'enumerable', 'comparable',
            'equatable', 'hashable', 'serializable', 'cloneable', 'disposable', 'observable', 'observer',
            'subject', 'publisher', 'subscriber', 'listener', 'handler', 'callback', 'delegate', 'event',
            'signal', 'slot', 'hook', 'middleware', 'plugin', 'extension', 'addon', 'module', 'package',
            'library', 'framework', 'platform', 'runtime', 'engine', 'compiler', 'interpreter', 'assembler',
            'linker', 'loader', 'debugger', 'profiler', 'analyzer', 'optimizer', 'minifier', 'obfuscator',
            'packager', 'bundler', 'builder', 'tester', 'runner', 'deployer', 'monitor', 'logger', 'tracer',
            'profiler', 'debugger', 'inspector', 'visualizer', 'analyzer', 'validator', 'verifier', 'checker',
            'linter', 'formatter', 'beautifier', 'minifier', 'compressor', 'obfuscator', 'encryptor', 'decryptor',
            'encoder', 'decoder', 'serializer', 'deserializer', 'marshaller', 'unmarshaller', 'parser', 'lexer',
            'tokenizer', 'scanner', 'reader', 'writer', 'stream', 'buffer', 'cache', 'pool', 'queue', 'stack',
            'list', 'array', 'vector', 'matrix', 'tensor', 'graph', 'tree', 'heap', 'trie', 'bloom', 'hash',
            'map', 'set', 'bag', 'multiset', 'dictionary', 'hashtable', 'hashmap', 'hashset', 'linkedlist',
            'doubly', 'circular', 'skip', 'btree', 'rbtree', 'avltree', 'splay', 'treap', 'segment', 'fenwick',
            'disjoint', 'union', 'find', 'kruskal', 'prim', 'dijkstra', 'bellman', 'floyd', 'warshall', 'ford',
            'fulkerson', 'edmonds', 'karp', 'hungarian', 'assignment', 'matching', 'bipartite', 'maxflow',
            'mincut', 'maxflow-mincut', 'mincost', 'maxflow', 'mincost-maxflow', 'transportation', 'assignment',
            'transshipment', 'network', 'flow', 'circulation', 'feasible', 'optimal', 'solution', 'algorithm',
            'heuristic', 'metaheuristic', 'genetic', 'evolutionary', 'swarm', 'ant', 'bee', 'particle', 'simulated',
            'annealing', 'tabu', 'search', 'local', 'global', 'gradient', 'descent', 'ascent', 'hill', 'climbing',
            'random', 'walk', 'restart', 'variable', 'neighborhood', 'constraint', 'satisfaction', 'programming',
            'linear', 'integer', 'quadratic', 'convex', 'nonlinear', 'dynamic', 'stochastic', 'robust', 'fuzzy',
            'multiobjective', 'goal', 'lexicographic', 'weighted', 'epsilon', 'constraint', 'method', 'technique',
            'approach', 'strategy', 'policy', 'rule', 'law', 'principle', 'theorem', 'lemma', 'corollary',
            'axiom', 'postulate', 'definition', 'proposition', 'conjecture', 'proof', 'induction', 'deduction',
            'abduction', 'inference', 'reasoning', 'logic', 'propositional', 'predicate', 'first-order',
            'second-order', 'higher-order', 'modal', 'temporal', 'epistemic', 'deontic', 'doxastic', 'alethic',
            'computational', 'complexity', 'time', 'space', 'memory', 'storage', 'bandwidth', 'latency',
            'throughput', 'scalability', 'performance', 'efficiency', 'effectiveness', 'usability', 'accessibility',
            'security', 'privacy', 'integrity', 'availability', 'reliability', 'fault', 'tolerance', 'redundancy',
            'backup', 'restore', 'recovery', 'disaster', 'continuity', 'business', 'impact', 'analysis', 'risk',
            'assessment', 'management', 'mitigation', 'avoidance', 'transfer', 'acceptance', 'retention',
            'treatment', 'response', 'incident', 'crisis', 'emergency', 'contingency', 'plan', 'procedure',
            'policy', 'standard', 'guideline', 'best', 'practice', 'framework', 'model', 'maturity', 'capability',
            'process', 'improvement', 'quality', 'assurance', 'control', 'testing', 'validation', 'verification',
            'certification', 'accreditation', 'compliance', 'regulation', 'legislation', 'law', 'ethics',
            'morality', 'responsibility', 'accountability', 'transparency', 'explainability', 'interpretability',
            'fairness', 'bias', 'discrimination', 'equity', 'equality', 'diversity', 'inclusion', 'accessibility',
            'sustainability', 'environmental', 'social', 'governance', 'esg', 'csr', 'corporate', 'citizenship',
            'philanthropy', 'charity', 'donation', 'volunteer', 'community', 'engagement', 'stakeholder',
            'shareholder', 'customer', 'client', 'user', 'consumer', 'producer', 'supplier', 'vendor', 'partner',
            'collaborator', 'competitor', 'rival', 'enemy', 'friend', 'ally', 'coalition', 'alliance', 'merger',
            'acquisition', 'takeover', 'spinoff', 'divestiture', 'restructuring', 'reorganization', 'bankruptcy',
            'liquidation', 'insolvency', 'receivership', 'administration', 'conservatorship', 'trusteeship',
            'custodianship', 'guardianship', 'wardship', 'protectorate', 'mandate', 'trust', 'estate', 'will',
            'testament', 'inheritance', 'bequest', 'legacy', 'devise', 'gift', 'donation', 'endowment', 'grant',
            'scholarship', 'fellowship', 'award', 'prize', 'medal', 'trophy', 'cup', 'championship', 'title',
            'degree', 'diploma', 'certificate', 'license', 'permit', 'authorization', 'approval', 'consent',
            'permission', 'waiver', 'release', 'discharge', 'acquittal', 'conviction', 'sentence', 'punishment',
            'penalty', 'fine', 'fee', 'charge', 'cost', 'expense', 'price', 'value', 'worth', 'utility', 'benefit',
            'advantage', 'disadvantage', 'drawback', 'limitation', 'constraint', 'restriction', 'prohibition',
            'ban', 'embargo', 'sanction', 'boycott', 'blacklist', 'whitelist', 'graylist', 'watchlist', 'denylist',
            'allowlist', 'blocklist', 'firewall', 'filter', 'proxy', 'gateway', 'router', 'switch', 'hub', 'bridge',
            'repeater', 'amplifier', 'modem', 'codec', 'encoder', 'decoder', 'multiplexer', 'demultiplexer',
            'converter', 'transformer', 'adapter', 'translator', 'interpreter', 'compiler', 'assembler', 'linker',
            'loader', 'executor', 'scheduler', 'dispatcher', 'allocator', 'deallocator', 'garbage', 'collector',
            'memory', 'manager', 'resource', 'manager', 'file', 'system', 'database', 'manager', 'transaction',
            'processor', 'query', 'optimizer', 'executor', 'planner', 'parser', 'analyzer', 'rewriter', 'validator',
            'checker', 'verifier', 'compiler', 'frontend', 'backend', 'middle', 'end', 'optimizer', 'code', 'generator',
            'assembler', 'linker', 'loader', 'debugger', 'profiler', 'tracer', 'monitor', 'logger', 'auditor',
            'security', 'scanner', 'analyzer', 'detector', 'prevention', 'protection', 'defense', 'offense',
            'attack', 'exploit', 'vulnerability', 'weakness', 'flaw', 'bug', 'defect', 'hole', 'backdoor',
            'trojan', 'virus', 'worm', 'malware', 'ransomware', 'spyware', 'adware', 'rootkit', 'bootkit',
            'keylogger', 'sniffer', 'packet', 'capture', 'spoofing', 'phishing', 'spear', 'whaling', 'vishing',
            'smishing', 'social', 'engineering', 'impersonation', 'masquerading', 'pretexting', 'baiting',
            'quid', 'pro', 'honey', 'trap', 'honeypot', 'decoy', 'lure', 'bait', 'trap', 'snare', 'net',
            'web', 'spider', 'crawler', 'scraper', 'bot', 'robot', 'agent', 'crawler', 'spider', 'scrape',
            'extract', 'parse', 'analyze', 'process', 'transform', 'load', 'store', 'save', 'write', 'read',
            'fetch', 'retrieve', 'download', 'upload', 'sync', 'backup', 'restore', 'recover', 'repair',
            'fix', 'patch', 'update', 'upgrade', 'downgrade', 'install', 'uninstall', 'remove', 'delete',
            'erase', 'wipe', 'clean', 'sanitize', 'purge', 'destroy', 'shred', 'burn', 'recycle', 'reuse',
            'reduce', 'refuse', 'repurpose', 'upcycle', 'downcycle', 'biodegrade', 'compost', 'recyclable',
            'reusable', 'sustainable', 'eco', 'friendly', 'green', 'clean', 'renewable', 'solar', 'wind',
            'hydro', 'geothermal', 'biomass', 'biofuel', 'electric', 'hybrid', 'fuel', 'cell', 'battery',
            'accumulator', 'capacitor', 'resistor', 'inductor', 'transistor', 'diode', 'led', 'lcd', 'oled',
            'amoled', 'qled', 'microled', 'nanole', 'quantum', 'dot', 'pixel', 'resolution', 'hd', 'fullhd',
            '4k', '8k', 'uhd', 'qhd', 'wqhd', 'fhd', 'hdmi', 'displayport', 'usb', 'thunderbolt', 'lightning',
            'bluetooth', 'wifi', 'ethernet', 'lan', 'wan', 'man', 'pan', 'can', 'gan', 'internet', 'intranet',
            'extranet', 'vpn', 'proxy', 'tor', 'onion', 'darknet', 'deepweb', 'surface', 'web', 'world', 'wide',
            'web', 'www', 'http', 'https', 'ftp', 'sftp', 'ftps', 'smtp', 'pop3', 'imap', 'dns', 'dhcp', 'ntp',
            'snmp', 'ldap', 'kerberos', 'oauth', 'openid', 'saml', 'jwt', 'cookie', 'session', 'token', 'api',
            'rest', 'graphql', 'soap', 'xmlrpc', 'jsonrpc', 'grpc', 'websocket', 'sse', 'long', 'polling',
            'comet', 'bayeux', 'atmosphere', 'socket', 'io', 'signalr', 'firebase', 'pubsub', 'mqtt', 'amqp',
            'stomp', 'coap', 'xmpp', 'irc', 'sip', 'rtsp', 'rtp', 'rtcp', 'sdp', 'sctp', 'dccp', 'udp', 'tcp',
            'ip', 'ipv4', 'ipv6', 'icmp', 'igmp', 'arp', 'rarp', 'ndp', 'ospf', 'rip', 'bgp', 'egp', 'igp',
            'egp', 'igp', 'egp', 'igp', 'egp', 'igp'
        }

        # فیلتر کلمات
        filtered_words = [
            word for word in words
            if len(word) >= 3  # حداقل 3 حرف
               and word not in stop_words  # حذف کلمات غیرمرتبط
               and not word.isdigit()  # حذف اعداد خالص
               and not (word[0].isdigit() and len(word) <= 5)  # حذف کدهای عددی کوتاه
               and not re.match(r'^[a-z]+$', word) or len(word) <= 20  # حذف کلمات انگلیسی بسیار طولانی
        ]

        return filtered_words

    def _suggest_keywords(self, words, language):
        """پیشنهاد کلمات کلیدی"""
        if not words:
            return []
        word_counter = Counter(words)
        suggestions = []
        for word, count in word_counter.most_common(30):
            if len(word) >= 4:
                suggestions.append({
                    'keyword': word,
                    'frequency': count,
                    'length': len(word),
                    'language': language
                })
        return suggestions[:15]

    def _detect_site_type(self, text):
        """تشخیص نوع سایت بر اساس متن"""
        if not text or not isinstance(text, str):
            return "عمومی"

        # تبدیل به حروف کوچک برای جستجوی بهتر
        text_lower = text.lower()

        # کلمات کلیدی برای تشخیص نوع سایت
        site_keywords = {
            "آموزشی": ["دانشگاه", "آموزش", "دانشجو", "پژوهش", "faculty", "course", "learning", "درس", "مدرسه", "استاد",
                       "تحصیل", "رشته", "ترم", "دانشکده", "پایان‌نامه"],
            "خبری": ["خبر", "گزارش", "breaking", "news", "اخبار", "روزنامه", "تیتر", "گزارشگر", "خبرگزاری"],
            "فروشگاهی": ["خرید", "قیمت", "سبد", "cart", "shop", "فروشگاه", "محصول", "تخفیف", "کالا", "فروش", "آنلاین",
                         "مارکت", "فروشگاه اینترنتی"],
            "شرکتی": ["شرکت", "درباره ما", "services", "company", "about", "خدمات", "تماس", "پروژه", "همکاری", "تیم",
                      "ماموریت", "چشم‌انداز"],
            "وبلاگ": ["وبلاگ", "مقاله", "نوشته", "blog", "post", "پست", "نویسنده", "کامنت", "نظر", "دیدگاه", "تحلیل",
                      "بلاگ"],
            "خدماتی": ["خدمات", "سرویس", "service", "پشتیبانی", "support", "رزرو", "نوبت", "مشاوره", "درخواست",
                       "ثبت‌نام", "فرم"],
            "دانشگاهی": ["دانشگاه", "استاد", "تحصیل", "رشته", "ترم", "دانشکده", "پایان‌نامه", "پروژه دانشجویی",
                         "کارشناسی", "ارشد", "دکترا", "واحد", "درس"],
            "سازمانی": ["سازمان", "اداره", "دولت", "وزارت", "نهاد", "موسسه", "مرکز", "اداری", "رسمی", "دولتی", "عمومی"]
        }

        # شمارش تطابق‌ها برای هر نوع سایت
        matches = {}
        for site_type, keywords in site_keywords.items():
            count = 0
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    count += 1
            if count > 0:
                matches[site_type] = count

        # بازگرداندن نوع سایت با بیشترین تطابق
        if matches:
            return max(matches, key=matches.get)

        return "عمومی"
    def _categorize_topics(self, words, language):
        """دسته‌بندی موضوعی"""
        if not words:
            return []
        if language == 'fa':
            topics = {
                'تکنولوژی': ['برنامه', 'کامپیوتر', 'نرم‌افزار', 'اینترنت', 'موبایل', 'اپلیکیشن'],
                'آموزشی': ['آموزش', 'دانشگاه', 'تحصیل', 'درس', 'کتاب', 'مدرسه'],
                'سلامتی': ['سلامت', 'درمان', 'بیمار', 'پزشک', 'دارو', 'بیماری'],
                'اقتصاد': ['اقتصاد', 'پول', 'سرمایه', 'بازار', 'سهام', 'تجارت'],
                'فرهنگی': ['فرهنگ', 'هنر', 'ادبیات', 'موسیقی', 'فیلم', 'تئاتر'],
            }
        else:
            topics = {
                'Technology': ['program', 'computer', 'software', 'internet', 'mobile', 'application'],
                'Education': ['education', 'university', 'study', 'lesson', 'book', 'school'],
                'Health': ['health', 'treatment', 'patient', 'doctor', 'medicine', 'disease'],
                'Business': ['business', 'money', 'capital', 'market', 'stock', 'trade'],
                'Entertainment': ['entertainment', 'art', 'music', 'movie', 'game', 'sport'],
            }
        categories = []
        for topic, keywords in topics.items():
            matches = 0
            for keyword in keywords:
                for word in words:
                    if keyword.lower() in word.lower():
                        matches += 1
            if matches > 0:
                categories.append({
                    'topic': topic,
                    'match_score': matches,
                    'keywords_found': matches
                })
        categories.sort(key=lambda x: x['match_score'], reverse=True)
        return categories[:5]

    def _check_heading_hierarchy(self, text_content):
        """بررسی سلسله مراتب تیترها"""
        h_counts = {
            'h1': len(text_content.get('h1_list', [])),
            'h2': len(text_content.get('h2_list', [])),
            'h3': len(text_content.get('h3_list', [])),
            'h4': len(text_content.get('h4_list', [])),
            'h5': len(text_content.get('h5_list', [])),
            'h6': len(text_content.get('h6_list', [])),
        }
        issues = []
        if h_counts['h1'] == 0:
            issues.append('هیچ تیتر H1 یافت نشد')
        elif h_counts['h1'] > 1:
            issues.append(f'تعداد زیاد تیتر H1 ({h_counts["h1"]})')
        if h_counts['h3'] > 0 and h_counts['h2'] == 0:
            issues.append('تیتر H3 بدون تیتر H2 والد')
        if h_counts['h4'] > 0 and h_counts['h3'] == 0:
            issues.append('تیتر H4 بدون تیتر H3 والد')
        return {
            'hierarchy_valid': len(issues) == 0,
            'issues': issues,
            'h_counts': h_counts,
        }

    def _analyze_links(self, response):
        """تحلیل لینک‌های صفحه"""
        links = response.css('a')
        total_links = len(links)
        internal_links = 0
        external_links = 0
        nofollow_links = 0
        broken_links = 0
        anchor_texts = []
        base_domain = urlparse(response.url).netloc

        for link in links[:100]:
            href = link.attrib.get('href', '')
            rel = link.attrib.get('rel', '').lower()
            text = ''.join(link.css('::text').getall()).strip()

            if text:
                anchor_texts.append(text[:50])

            if href:
                if 'nofollow' in rel:
                    nofollow_links += 1
                if href.startswith('#') or href.startswith('javascript:'):
                    continue
                try:
                    full_url = urljoin(response.url, href)
                    parsed = urlparse(full_url)
                    if parsed.netloc == base_domain or not parsed.netloc:
                        internal_links += 1
                    else:
                        external_links += 1
                except:
                    broken_links += 1

        anchor_text_counter = Counter(anchor_texts)
        anchor_text_stats = {
            'total_anchor_texts': len(anchor_texts),
            'unique_anchor_texts': len(anchor_text_counter),
            'most_common': dict(anchor_text_counter.most_common(10))
        }

        return {
            'total_links': total_links,
            'internal_links': internal_links,
            'external_links': external_links,
            'nofollow_links': nofollow_links,
            'broken_links': broken_links,
            'anchor_text_stats': anchor_text_stats,
        }

    def _analyze_resources(self, response):
        """تحلیل منابع صفحه"""
        images = response.css('img')
        scripts = response.css('script[src]')
        stylesheets = response.css('link[rel="stylesheet"]')
        iframes = response.css('iframe')

        image_analysis = []
        for img in images[:20]:
            src = img.attrib.get('src', '')
            alt = img.attrib.get('alt', '')
            title = img.attrib.get('title', '')
            image_analysis.append({
                'src': src[:100],
                'has_alt': bool(alt.strip()),
                'alt_length': len(alt),
                'has_title': bool(title.strip()),
                'is_lazy': 'loading' in img.attrib and img.attrib['loading'] == 'lazy',
            })

        return {
            'images': image_analysis,
            'image_count': len(images),
            'images_with_alt': len([img for img in image_analysis if img['has_alt']]),
            'scripts': len(scripts),
            'stylesheets': len(stylesheets),
            'iframes': len(iframes),
            'videos': len(response.css('video')),
            'audios': len(response.css('audio')),
            'fonts': len(response.css('link[rel*="font"]')),
        }

    def _analyze_seo(self, response, html_content):
        """تحلیل سئو"""
        has_canonical = bool(response.css('link[rel="canonical"]').get())
        has_robots_tag = bool(response.css('meta[name="robots"]').get())
        has_viewport = bool(response.css('meta[name="viewport"]').get())
        has_schema = 'schema.org' in html_content or 'itemtype=' in html_content
        has_open_graph = bool(response.css('meta[property^="og:"]').get())
        has_twitter_cards = bool(response.css('meta[name^="twitter:"]').get())

        return {
            'has_canonical': has_canonical,
            'has_robots_tag': has_robots_tag,
            'has_viewport': has_viewport,
            'has_schema': has_schema,
            'has_open_graph': has_open_graph,
            'has_twitter_cards': has_twitter_cards,
        }

    # =====================
    # متدهای محاسبه امتیاز
    # =====================

    def _calculate_structure_score(self, structure_info):
        """محاسبه امتیاز ساختار"""
        score = 50
        if structure_info.get('has_html5'):
            score += 10
        dom_depth = structure_info.get('dom_depth', 0)
        if dom_depth > 15:
            score -= 10
        elif dom_depth > 20:
            score -= 20
        semantic_tags = ['header', 'footer', 'nav', 'main', 'article', 'section', 'aside']
        tag_counts = structure_info.get('tag_counts', {})
        semantic_count = sum(tag_counts.get(tag, 0) for tag in semantic_tags)
        if semantic_count > 0:
            score += min(20, semantic_count * 2)
        return max(0, min(100, score))

    def _calculate_content_score(self, content_analysis):
        """محاسبه امتیاز محتوا - ✅ اضافه شد!"""
        if not content_analysis:
            return 0
        return content_analysis.get('content_quality_score', 0)

    def _calculate_content_quality_score(self, word_count, unique_words, sentence_count, readability):
        """محاسبه امتیاز کیفیت محتوا"""
        if word_count == 0:
            return 0
        score = 0
        if word_count >= 300:
            score += 30
        elif word_count >= 150:
            score += 20
        elif word_count >= 50:
            score += 10
        diversity = (unique_words / word_count) * 100 if word_count > 0 else 0
        if diversity > 60:
            score += 20
        elif diversity > 40:
            score += 10
        if readability >= 60:
            score += 30
        elif readability >= 40:
            score += 20
        elif readability >= 20:
            score += 10
        if sentence_count >= 10:
            score += 20
        elif sentence_count >= 5:
            score += 10
        return min(100, score)

    def _calculate_seo_score(self, seo_info, title, meta_info):
        """محاسبه امتیاز سئو"""
        score = 0
        if title:
            title_len = len(title)
            if 30 <= title_len <= 60:
                score += 15
            elif title_len > 0:
                score += 5
        description = meta_info.get('description', '')
        if description:
            desc_len = len(description)
            if 120 <= desc_len <= 160:
                score += 15
            elif desc_len > 0:
                score += 5
        if seo_info.get('has_viewport'):
            score += 10
        if seo_info.get('has_canonical'):
            score += 10
        if seo_info.get('has_robots_tag'):
            score += 5
        if seo_info.get('has_schema'):
            score += 15
        if seo_info.get('has_open_graph'):
            score += 10
        if seo_info.get('has_twitter_cards'):
            score += 5
        return min(100, score)

    def _calculate_performance_score(self, response, load_time):
        """محاسبه امتیاز عملکرد"""
        score = 100
        if load_time > 10:
            score -= 40
        elif load_time > 5:
            score -= 20
        elif load_time > 3:
            score -= 10
        size_mb = len(response.body) / (1024 * 1024)
        if size_mb > 5:
            score -= 30
        elif size_mb > 2:
            score -= 15
        elif size_mb > 1:
            score -= 5
        return max(0, min(100, score))

    def _calculate_accessibility_score(self, response):
        """محاسبه امتیاز دسترسی‌پذیری"""
        score = 50
        images = response.css('img')
        if images:
            images_with_alt = len([img for img in images if img.attrib.get('alt')])
            alt_percentage = (images_with_alt / len(images)) * 100 if images else 0
            if alt_percentage == 100:
                score += 30
            elif alt_percentage >= 80:
                score += 20
            elif alt_percentage >= 50:
                score += 10
        if response.css('html[lang]').get():
            score += 10
        h1_count = len(response.css('h1'))
        if h1_count == 1:
            score += 10
        return min(100, score)

    def errback_handler(self, failure):
        """مدیریت خطاها"""
        self.logger.error(f"❌ Request failed: {failure.value}")
        error_data = {
            "url": self.original_url,
            "error": str(failure.value),
            "crawl_timestamp": datetime.now().isoformat(),
        }
        self._save_data(error_data)

    def _save_data(self, new_data):
        """ذخیره داده در فایل JSON - ✅ ساختار صحیح"""
        try:
            all_data = []

            # خواندن داده‌های موجود
            if self.output_file.exists() and self.output_file.stat().st_size > 0:
                try:
                    with open(self.output_file, "r", encoding="utf-8") as f:
                        existing_data = json.load(f)
                        if isinstance(existing_data, list):
                            all_data = existing_data
                        elif isinstance(existing_data, dict):
                            all_data = [existing_data]
                except Exception as e:
                    self.logger.error(f"❌ خطا در خواندن فایل موجود: {e}")
                    all_data = []

            # ✅ اضافه کردن داده جدید فقط اگر حاوی ساختار اصلی باشد
            if isinstance(new_data, dict):
                # بررسی اینکه داده حاوی ساختار اصلی است
                has_basic_structure = (
                        'basic_info' in new_data or
                        'structure' in new_data or
                        'content' in new_data
                )

                if has_basic_structure:
                    all_data.append(new_data)
                    self.logger.info(f"✅ داده معتبر اضافه شد: {new_data.get('url', 'نامشخص')}")
                else:
                    self.logger.warning(f"⚠️ داده نامعتبر نادیده گرفته شد: {list(new_data.keys())[:5]}")
            else:
                self.logger.warning(f"⚠️ نوع داده نامعتبر: {type(new_data)}")

            # ذخیره تمام داده‌ها
            with open(self.output_file, "w", encoding="utf-8") as f:
                json.dump(all_data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"💾 {len(all_data)} مورد در {self.output_file} ذخیره شد")

        except Exception as e:
            self.logger.error(f"❌ خطای ذخیره‌سازی: {e}")
            import traceback
            traceback.print_exc()