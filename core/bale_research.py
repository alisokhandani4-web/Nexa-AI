
import logging
import re
import requests

from datetime import datetime, timezone

import main as nexa
from core.research_quality import ResearchQuality


class BaleResearchService:
    """Nexa AI Research Engine 2.8"""

    STOPWORDS = {
        "the", "a", "an", "and", "or", "of", "in", "on",
        "for", "to", "from", "with", "by", "is", "are",
        "was", "were", "what", "how", "why", "when",
        "where", "which", "who",
        "به", "از", "در", "با", "برای", "و", "یا",
        "را", "که", "این", "آن", "یک", "چه", "چگونه",
        "چرا", "است", "هست", "های", "ها"
    }

    AFFILIATION_MARKERS = {
        "university", "department", "faculty", "institute",
        "school of", "college", "research center", "laboratory",
        "دانشگاه", "دانشکده", "گروه آموزشی", "مرکز تحقیقات"
    }

    def __init__(self):
        self.session = requests.Session()
        self.last_search_by_chat = {}
        self.logger = logging.getLogger("NexaAI.BaleResearch")

    # TEXT UTILITIES

    @staticmethod
    def clean(value):
        if value is None or isinstance(value, (dict, list)):
            return ""

        text = str(value)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = text.replace("**", "").replace("__", "")
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def normalize(text):
        text = str(text or "").lower()

        replacements = {
            "ي": "ی", "ك": "ک", "أ": "ا",
            "إ": "ا", "ؤ": "و", "ة": "ه", "ۀ": "ه"
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text

    @classmethod
    def tokenize(cls, text):
        words = re.findall(
            r"[a-z0-9]+|[\u0600-\u06FF]+",
            cls.normalize(text)
        )

        return {
            word for word in words
            if len(word) > 1 and word not in cls.STOPWORDS
        }

    # API DATA EXTRACTION

    @classmethod
    def get_document(cls, hit):
        if not isinstance(hit, dict):
            return {}

        document = hit.get("document", {})
        return document if isinstance(document, dict) else {}

    @classmethod
    def extract_snippet_text(cls, snippets):
        texts = []

        if not isinstance(snippets, list):
            return ""

        for snippet in snippets:
            if isinstance(snippet, str):
                text = cls.clean(snippet)

            elif isinstance(snippet, dict):
                text = cls.clean(
                    snippet.get("text")
                    or snippet.get("snippet")
                    or snippet.get("content")
                    or snippet.get("body")
                    or ""
                )
            else:
                text = ""

            if text:
                texts.append(text)

        return " ".join(texts)

    @classmethod
    def get_fields(cls, hit):
        document = cls.get_document(hit)

        return {
            "title": cls.clean(document.get("title", "")),
            "abstract": cls.clean(
                document.get("abstract")
                or document.get("summary")
                or document.get("description")
                or ""
            ),
            "snippets": cls.extract_snippet_text(
                hit.get("snippets", [])
            )
        }

    # METADATA

    @classmethod
    def format_date(cls, value):
        if not value:
            return "در اطلاعات دریافتی موجود نیست"

        try:
            if isinstance(value, (int, float)):
                timestamp = value

                if timestamp > 100000000000:
                    timestamp /= 1000

                return datetime.fromtimestamp(
                    timestamp,
                    tz=timezone.utc
                ).strftime("%Y-%m-%d")

            text = str(value).strip()

            try:
                return datetime.fromisoformat(
                    text.replace("Z", "+00:00")
                ).strftime("%Y-%m-%d")
            except ValueError:
                return text

        except (ValueError, TypeError, OSError, OverflowError):
            return "در اطلاعات دریافتی موجود نیست"

    @classmethod
    def format_authors(cls, authors):
        if not authors:
            return "در اطلاعات دریافتی موجود نیست"

        if isinstance(authors, str):
            authors = [authors]

        if not isinstance(authors, list):
            return "در اطلاعات دریافتی موجود نیست"

        names = []

        for author in authors:
            if isinstance(author, str):
                name = cls.clean(author)

            elif isinstance(author, dict):
                given = cls.clean(author.get("given", ""))
                family = cls.clean(author.get("family", ""))

                name = (
                    f"{given} {family}".strip()
                    if given or family
                    else cls.clean(
                        author.get("full_name")
                        or author.get("author_name")
                        or author.get("name")
                        or ""
                    )
                )
            else:
                continue

            if not name or len(name) > 100:
                continue

            if any(
                marker in name.lower()
                for marker in cls.AFFILIATION_MARKERS
            ):
                continue

            if name not in names:
                names.append(name)

        return (
            "، ".join(names[:10])
            if names else "در اطلاعات دریافتی موجود نیست"
        )

    @classmethod
    def get_publisher(cls, document):
        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        publisher = (
            metadata.get("publisher")
            or document.get("publisher")
            or document.get("journal")
            or metadata.get("journal")
        )

        return (
            cls.clean(publisher)
            if publisher
            else "در اطلاعات دریافتی موجود نیست"
        )

    @classmethod
    def get_language(cls, document):
        languages = (
            document.get("languages")
            or document.get("language")
        )

        if isinstance(languages, list):
            values = [
                cls.clean(x)
                for x in languages
                if cls.clean(x)
            ]
            return ", ".join(values) if values else "نامشخص"

        if isinstance(languages, str) and languages.strip():
            return languages.strip()

        return "در اطلاعات دریافتی موجود نیست"

    @classmethod
    def get_source_url(cls, document):
        uris = document.get("uris")

        if not uris:
            metadata = document.get("metadata", {})
            if isinstance(metadata, dict):
                uris = metadata.get("uris")

        if isinstance(uris, str):
            uris = [uris]

        if not isinstance(uris, list):
            return ""

        for uri in uris:
            if isinstance(uri, str) and uri.startswith(
                ("http://", "https://")
            ):
                return uri

            if isinstance(uri, dict):
                value = uri.get("uri") or uri.get("url")

                if isinstance(value, str) and value.startswith(
                    ("http://", "https://")
                ):
                    return value

        return ""

    @classmethod
    def get_doi(cls, document):
        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        doi = (
            document.get("doi")
            or document.get("DOI")
            or metadata.get("doi")
            or metadata.get("DOI")
        )

        if doi:
            return cls.clean(doi)

        identifiers = document.get("identifiers")

        if isinstance(identifiers, dict):
            doi = identifiers.get("doi") or identifiers.get("DOI")

            if doi:
                return cls.clean(doi)

        if isinstance(identifiers, list):
            for item in identifiers:
                if isinstance(item, dict):
                    if str(item.get("type", "")).lower() == "doi":
                        return cls.clean(item.get("value", ""))

        return "در اطلاعات دریافتی موجود نیست"

    # SCORING


    # SCORING

    @classmethod
    def _tokenize_terms(cls, text):
        """Tokenize text while preserving word frequency."""
        words = re.findall(
            r"[a-z0-9]+|[\u0600-\u06FF]+",
            cls.normalize(text)
        )

        stopwords = {
            cls.normalize(word) for word in cls.STOPWORDS
        }

        return [
            word for word in words
            if len(word) > 1 and word not in stopwords
        ]

    @classmethod
    def _bm25_raw_scores(cls, query_terms, documents, k1=1.5, b=0.75):
        """Calculate BM25 scores for one document field."""
        tokenized_docs = [
            cls._tokenize_terms(document)
            for document in documents
        ]

        doc_count = len(tokenized_docs)

        if not doc_count or not query_terms:
            return [0.0] * doc_count

        doc_lengths = [len(doc) for doc in tokenized_docs]
        avg_length = sum(doc_lengths) / doc_count

        if avg_length <= 0:
            return [0.0] * doc_count

        document_frequency = {}

        for tokens in tokenized_docs:
            for term in set(tokens):
                document_frequency[term] = (
                    document_frequency.get(term, 0) + 1
                )

        idf = {}

        for term in set(query_terms):
            df = document_frequency.get(term, 0)

            idf[term] = (
                __import__("math").log(
                    1 + (doc_count - df + 0.5) / (df + 0.5)
                )
            )

        scores = []

        for tokens, doc_length in zip(tokenized_docs, doc_lengths):
            frequencies = {}

            for term in tokens:
                frequencies[term] = frequencies.get(term, 0) + 1

            score = 0.0

            for term in set(query_terms):
                frequency = frequencies.get(term, 0)

                if frequency == 0:
                    continue

                denominator = frequency + k1 * (
                    1 - b + b * doc_length / avg_length
                )

                score += idf[term] * (
                    frequency * (k1 + 1) / denominator
                )

            scores.append(score)

        return scores

    @staticmethod
    def _normalize_scores(scores):
        """Normalize a score list to a 0-100 range."""
        maximum = max(scores, default=0.0)

        if maximum <= 0:
            return [0.0] * len(scores)

        return [
            round(score / maximum * 100, 2)
            for score in scores
        ]

    @classmethod
    def calculate_bm25_scores(cls, query, hits):
        """Calculate weighted BM25 scores for research results."""
        query_terms = cls._tokenize_terms(query)

        if not query_terms:
            return [
                {
                    "total": 0.0,
                    "title": 0.0,
                    "abstract": 0.0,
                    "content": 0.0,
                    "phrase": 0.0
                }
                for _ in hits
            ]

        fields = [
            cls.get_fields(hit)
            for hit in hits
        ]

        title_raw = cls._bm25_raw_scores(
            query_terms,
            [item["title"] for item in fields]
        )

        abstract_raw = cls._bm25_raw_scores(
            query_terms,
            [item["abstract"] for item in fields]
        )

        content_raw = cls._bm25_raw_scores(
            query_terms,
            [item["snippets"] for item in fields]
        )

        title_scores = cls._normalize_scores(title_raw)
        abstract_scores = cls._normalize_scores(abstract_raw)
        content_scores = cls._normalize_scores(content_raw)

        normalized_query = cls.normalize(query).strip()

        results = []

        for index, item in enumerate(fields):
            normalized_title = cls.normalize(item["title"])

            phrase_score = (
                100.0
                if normalized_query
                and normalized_query in normalized_title
                else 0.0
            )

            total_score = (
                title_scores[index] * 0.35
                + abstract_scores[index] * 0.35
                + content_scores[index] * 0.25
                + phrase_score * 0.05
            )

            results.append({
                "total": round(total_score, 2),
                "title": title_scores[index],
                "abstract": abstract_scores[index],
                "content": content_scores[index],
                "phrase": phrase_score
            })

        return results

    @classmethod
    def calculate_lexical_coverage(cls, query, hit):
        """Legacy coverage metric retained for compatibility."""
        query_terms = cls.tokenize(query)

        if not query_terms:
            return {
                "total": 0.0,
                "title": 0.0,
                "abstract": 0.0,
                "content": 0.0,
                "phrase": 0.0
            }

        fields = cls.get_fields(hit)

        title_terms = cls.tokenize(fields["title"])
        abstract_terms = cls.tokenize(fields["abstract"])
        content_terms = cls.tokenize(fields["snippets"])

        total = len(query_terms)

        title_score = len(query_terms & title_terms) / total * 100
        abstract_score = len(query_terms & abstract_terms) / total * 100
        content_score = len(query_terms & content_terms) / total * 100

        normalized_query = cls.normalize(query).strip()
        normalized_title = cls.normalize(fields["title"])

        phrase_score = (
            100.0
            if normalized_query and normalized_query in normalized_title
            else 0.0
        )

        total_score = (
            title_score * 0.25
            + abstract_score * 0.40
            + content_score * 0.25
            + phrase_score * 0.10
        )

        return {
            "total": round(total_score, 2),
            "title": round(title_score, 2),
            "abstract": round(abstract_score, 2),
            "content": round(content_score, 2),
            "phrase": round(phrase_score, 2)
        }

    @classmethod
    def get_api_score(cls, hit):
        value = hit.get("score")

        if isinstance(value, (int, float)):
            return float(value)

        return None

    @classmethod
    def score_hits(cls, query, hits):
        results = [
            hit for hit in hits
            if isinstance(hit, dict)
        ]

        bm25_scores = cls.calculate_bm25_scores(query, results)

        for hit, scores in zip(results, bm25_scores):
            quality = ResearchQuality.evaluate(hit)

            hit["_nexa_scores"] = scores
            hit["_nexa_lexical_coverage"] = scores["total"]
            hit["_nexa_quality"] = quality

        results.sort(
            key=lambda item: (
                item["_nexa_lexical_coverage"],
                cls.get_api_score(item) or 0
            ),
            reverse=True
        )

        return results


    # SEARCH

    def search(self, chat_id, query, limit=None):
        query = str(query or "").strip()

        if len(query) < 3:
            return {
                "success": False,
                "message": "موضوع جست‌وجو باید حداقل ۳ نویسه داشته باشد."
            }

        if len(query) > 500:
            return {
                "success": False,
                "message": "طول عبارت جست‌وجو بیش از حد مجاز است."
            }

        api_key = getattr(nexa, "API_KEY", None)

        if not api_key:
            return {
                "success": False,
                "message": "کلید API در تنظیمات Nexa پیدا نشد."
            }

        if limit is None:
            try:
                limit = nexa.config_manager.get("max_search_results")
            except Exception:
                limit = 5

        try:
            limit = max(1, min(int(limit), 20))
        except (TypeError, ValueError):
            limit = 5

        api_url = getattr(
            nexa,
            "API_URL",
            "https://api.machinelibrary.ai/v2/search/"
        )

        try:
            response = self.session.post(
                api_url,
                headers={
                    "X-Api-Key": api_key,
                    "Content-Type": "application/json"
                },
                json={"query": query, "limit": limit},
                timeout=(15, 60)
            )

            response.raise_for_status()
            data = response.json()

        except requests.Timeout:
            self.logger.warning("Research API timeout.")
            return {
                "success": False,
                "message": "زمان پاسخ‌گویی سرویس پژوهشی تمام شد."
            }

        except requests.RequestException as error:
            self.logger.error("Research API failed: %s", error)
            return {
                "success": False,
                "message": "ارتباط با سرویس پژوهشی برقرار نشد."
            }

        except ValueError:
            return {
                "success": False,
                "message": "پاسخ سرویس پژوهشی قابل پردازش نبود."
            }

        if not isinstance(data, dict):
            return {
                "success": False,
                "message": "ساختار پاسخ سرویس معتبر نیست."
            }

        hits = data.get("hits", [])

        if not isinstance(hits, list):
            hits = []

        hits = self.score_hits(query, hits)

        if not hits:
            return {
                "success": False,
                "message": "نتیجه‌ای برای این موضوع پیدا نشد."
            }

        self.last_search_by_chat[str(chat_id)] = {
            "query": query,
            "hits": hits
        }

        try:
            if nexa.config_manager.get("history_enabled"):
                nexa.history_manager.add(query, len(hits))
        except Exception as error:
            self.logger.warning("History save failed: %s", error)

        self.logger.info(
            "Research completed: %s results",
            len(hits)
        )

        return {
            "success": True,
            "message": "جست‌وجو با موفقیت انجام شد.",
            "query": query,
            "hits": hits
        }

    # REFERENCE DISPLAY

    @classmethod
    def format_reference_info(cls, quality):
        count = quality.get("references_count")
        status = quality.get("references_status")

        if count is None:
            return status or "اطلاعات مراجع در دسترس نیست"

        if count == 0:
            return "۰ مرجع؛ " + (
                status or "در داده دریافتی مرجعی ثبت نشده"
            )

        return f"{count} مرجع؛ {status or 'ثبت‌شده در داده‌های دریافتی'}"

    # RESULT FORMATTING

    # RESULT FORMATTING

    def format_results(self, query, hits):
        if not hits:
            return "نتیجه‌ای برای نمایش وجود ندارد."

        lines = [
            "🔎 نتایج پژوهش Nexa AI",
            f"موضوع: {query}",
            "مرتب‌سازی: الگوریتم BM25 و امتیازهای ترکیبی",
            ""
        ]

        for index, hit in enumerate(hits, start=1):
            document = self.get_document(hit)
            fields = self.get_fields(hit)

            quality = hit.get("_nexa_quality", {})
            scores = hit.get("_nexa_scores", {})
            metadata = document.get("metadata") or {}

            title = (
                fields.get("title")
                or metadata.get("title")
                or hit.get("title")
                or "عنوان در داده دریافتی موجود نیست"
            )

            lines.extend([
                f"{index}. {title}",
                f"نویسندگان: {self.format_authors(document.get('authors') or document.get('author'))}",
                f"تاریخ انتشار: {self.format_date(document.get('issued_at') or document.get('publication_date'))}",
                f"ناشر: {self.get_publisher(document)}",
                f"زبان: {self.get_language(document)}",
                f"نوع منبع: {quality.get('source_type', 'نامشخص')}",
                f"DOI: {self.get_doi(document)}",
                "",
                f"امتیاز BM25 Nexa: {scores.get('total', 0):.2f}%",
                f"  عنوان: {scores.get('title', 0):.2f}%",
                f"  چکیده: {scores.get('abstract', 0):.2f}%",
                f"  متن مقاله: {scores.get('content', 0):.2f}%",
                f"  تطابق عبارت کامل: {scores.get('phrase', 0):.2f}%"
            ])

            api_score = self.get_api_score(hit)

            if api_score is not None:
                lines.append(
                    f"امتیاز بازیابی API: {api_score:.4f}"
                )

            if quality:
                lines.extend([
                    "",
                    "ارزیابی کامل بودن اطلاعات:",
                    f"  امتیاز فراداده: {quality.get('metadata_score', 0):.2f}%",
                    f"  فیلدهای تکمیل‌شده: {quality.get('metadata_completed', 0)} از {quality.get('metadata_total', 0)}"
                ])

                missing = quality.get("missing_fields", [])

                lines.append(
                    "  اطلاعات ناقص: "
                    + (
                        "، ".join(missing)
                        if missing
                        else "موردی یافت نشد"
                    )
                )

                lines.extend([
                    "",
                    "ارزیابی علمی:",
                    f"  دسته منبع: {quality.get('source_category', 'نامشخص')}",
                    f"  وضعیت داوری: {quality.get('peer_review_status', 'نامشخص')}",
                    f"  مراجع: {self.format_reference_info(quality)}",
                    f"  وضعیت اعتبار علمی: {quality.get('scientific_validity_status', 'هنوز ارزیابی نشده')}"
                ])

            source_url = self.get_source_url(document)

            if source_url:
                lines.append(f"لینک منبع: {source_url}")

            lines.append("")

        lines.append(
            "توجه: امتیاز BM25 در هر مجموعه نتایج به‌صورت نسبی نرمال‌سازی می‌شود؛ "
            "بنابراین ۱۰۰ درصد به معنی بهترین امتیاز در همان مجموعه است، نه "
            "احتمال صحت یا اعتبار علمی. امتیاز فراداده فقط کامل بودن اطلاعات را "
            "می‌سنجد و وجود مراجع یا داوری به‌تنهایی تضمین‌کننده اعتبار علمی نیست."
        )

        return "\n".join(lines)




    # REPORT

    def create_report(self, chat_id):
        search_data = self.last_search_by_chat.get(str(chat_id))

        if not search_data:
            return (
                False,
                "ابتدا یک جست‌وجوی پژوهشی با دستور /research انجام بده."
            )

        query = search_data["query"]
        hits = search_data["hits"]

        try:
            report = nexa.build_research_report(query, hits)

            if not report:
                return False, "گزارشی برای ذخیره تولید نشد."

            report_path = nexa.save_report(
                report,
                prefix="nexa_bale_report"
            )

            if not report_path:
                return False, "ذخیره گزارش با مشکل مواجه شد."

            return (
                True,
                "✅ گزارش پژوهشی ساخته و ذخیره شد.\n"
                f"موضوع: {query}\n"
                f"تعداد نتایج: {len(hits)}\n"
                f"نام فایل: {report_path.name}"
            )

        except Exception as error:
            self.logger.exception(
                "Report creation failed: %s",
                error
            )
            return False, "هنگام ساخت گزارش خطایی رخ داد."
