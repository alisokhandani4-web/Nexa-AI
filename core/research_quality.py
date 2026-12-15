
class ResearchQuality:
    VERSION = "2.9.1"

    TYPE_LABELS = {
        "wiki": "دانشنامه",
        "article": "مقاله",
        "journal-article": "مقاله علمی",
        "book": "کتاب",
        "book-chapter": "فصل کتاب",
        "preprint": "پیش‌چاپ علمی",
        "report": "گزارش",
        "dataset": "مجموعه داده",
        "dissertation": "پایان‌نامه",
        "patent": "اختراع ثبت‌شده",
    }

    TYPE_CATEGORIES = {
        "wiki": "دانشنامه‌ای",
        "article": "مقاله",
        "journal-article": "مقاله مجله",
        "book": "کتاب",
        "book-chapter": "فصل کتاب",
        "preprint": "پیش‌چاپ",
        "report": "گزارش",
        "dataset": "داده پژوهشی",
        "dissertation": "پایان‌نامه",
        "patent": "سند اختراع",
    }

    METADATA_FIELDS = {
        "title": "عنوان",
        "abstract": "چکیده",
        "author": "نویسنده",
        "issued_at": "تاریخ انتشار",
        "publisher": "ناشر",
        "languages": "زبان",
        "DOI": "شناسه DOI",
        "URIs": "نشانی منبع",
    }

    REFERENCE_KEYS = (
        "references_uris",
        "references",
        "reference",
        "bibliography",
        "citations",
    )

    @staticmethod
    def has_value(value):
        if value is None:
            return False

        if isinstance(value, str):
            return bool(value.strip())

        if isinstance(value, (list, tuple, set, dict)):
            return len(value) > 0

        return True

    @staticmethod
    def get_metadata(document):
        if not isinstance(document, dict):
            return {}

        metadata = document.get("metadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        return metadata

    @staticmethod
    def first_value(*values):
        for value in values:
            if ResearchQuality.has_value(value):
                return value
        return None

    @classmethod
    def classify_source(cls, document):
        if not isinstance(document, dict):
            return "نوع نامشخص", "نامشخص"

        metadata = cls.get_metadata(document)

        raw_type = cls.first_value(
            document.get("type"),
            metadata.get("type"),
            document.get("document_type"),
        )

        generic_types = {
            "submission",
            "document",
            "unknown",
            "other",
            "item",
            "record",
            "message",
        }

        normalized = None

        if raw_type:
            normalized = (
                str(raw_type)
                .strip()
                .lower()
                .replace("_", "-")
                .replace(" ", "-")
            )

            aliases = {
                "wikipedia": "wiki",
                "encyclopedia": "wiki",
                "journalarticle": "journal-article",
                "bookchapter": "book-chapter",
                "social-media": "social-network",
                "social": "social-network",
                "blog": "website",
                "webpage": "website",
            }

            normalized = aliases.get(normalized, normalized)

            if normalized not in generic_types:
                labels = {
                    "social-network": "شبکه اجتماعی",
                    "website": "وب‌سایت",
                }

                categories = {
                    "social-network": "شبکه اجتماعی",
                    "website": "وب‌سایت و وبلاگ",
                }

                label = labels.get(
                    normalized,
                    cls.TYPE_LABELS.get(
                        normalized,
                        normalized.replace("-", " ").title()
                    )
                )

                category = categories.get(
                    normalized,
                    cls.TYPE_CATEGORIES.get(
                        normalized,
                        "سایر منابع"
                    )
                )

                return label, category

        uri_values = cls.first_value(
            document.get("uris"),
            metadata.get("uris"),
            document.get("url"),
            document.get("urls"),
        )

        if isinstance(uri_values, str):
            uri_values = [uri_values]

        if isinstance(uri_values, (list, tuple, set)):
            for uri in uri_values:
                if not isinstance(uri, str):
                    continue

                host = uri.strip().lower()

                if "://" in host:
                    host = host.split("://", 1)[1]

                host = host.split("/", 1)[0]
                host = host.split("?", 1)[0]
                host = host.split("#", 1)[0]
                host = host.split(":", 1)[0]
                host = host.removeprefix("www.")

                if (
                    host == "wikipedia.org"
                    or host.endswith(".wikipedia.org")
                ):
                    return "دانشنامه", "دانشنامه‌ای"

                if (
                    host == "reddit.com"
                    or host.endswith(".reddit.com")
                ):
                    return "شبکه اجتماعی", "شبکه اجتماعی"

                if host in (
                    "medium.com",
                    "blogspot.com",
                    "wordpress.com",
                ):
                    return "وب‌سایت", "وب‌سایت و وبلاگ"

        return "نوع نامشخص", "نامشخص"

    @classmethod
    def get_field_values(cls, document):
        metadata = cls.get_metadata(document)

        authors = cls.first_value(
            document.get("authors"),
            metadata.get("authors"),
            document.get("author"),
            metadata.get("author"),
        )

        issued_at = cls.first_value(
            document.get("issued_at"),
            metadata.get("issued_at"),
            document.get("publication_date"),
            metadata.get("publication_date"),
            document.get("published"),
        )

        publisher = cls.first_value(
            metadata.get("publisher"),
            document.get("publisher"),
            document.get("journal"),
            metadata.get("journal"),
        )

        doi = cls.first_value(
            document.get("DOI"),
            document.get("doi"),
            metadata.get("DOI"),
            metadata.get("doi"),
        )

        uris = cls.first_value(
            document.get("uris"),
            metadata.get("uris"),
            document.get("url"),
            document.get("urls"),
        )

        return {
            "title": document.get("title"),
            "abstract": document.get("abstract"),
            "author": authors,
            "issued_at": issued_at,
            "publisher": publisher,
            "languages": cls.first_value(
                document.get("languages"),
                metadata.get("languages"),
                document.get("language"),
            ),
            "DOI": doi,
            "URIs": uris,
        }

    @classmethod
    def assess_metadata(cls, document):
        fields = cls.get_field_values(document)

        checks = {}
        missing_fields = []
        completed = 0

        for key, label in cls.METADATA_FIELDS.items():
            exists = cls.has_value(fields.get(key))
            checks[key] = exists

            if exists:
                completed += 1
            else:
                missing_fields.append(label)

        total = len(cls.METADATA_FIELDS)
        score = round((completed / total) * 100, 2)

        return {
            "metadata_score": score,
            "metadata_completed": completed,
            "metadata_total": total,
            "missing_fields": missing_fields,
            "metadata_checks": checks,
        }

    @classmethod
    def assess_references(cls, document):
        """
        None means reference data was not supplied.
        Zero means an explicit empty reference collection was supplied.
        """

        if not isinstance(document, dict):
            return {
                "references_count": None,
                "references_available": False,
                "references_status": "داده مراجع در دسترس نیست",
            }

        metadata = cls.get_metadata(document)

        containers = [
            document,
            metadata,
        ]

        for container in containers:
            for key in cls.REFERENCE_KEYS:
                if key not in container:
                    continue

                value = container[key]

                if value is None:
                    continue

                if isinstance(value, dict):
                    count = len(value)

                elif isinstance(value, (list, tuple, set)):
                    count = len(value)

                else:
                    count = 1 if cls.has_value(value) else 0

                if count == 0:
                    status = "در داده دریافتی مرجعی ثبت نشده"
                else:
                    status = "مرجع در داده‌های دریافتی ثبت شده"

                return {
                    "references_count": count,
                    "references_available": True,
                    "references_status": status,
                }

        return {
            "references_count": None,
            "references_available": False,
            "references_status": "داده مراجع در پاسخ API موجود نیست",
        }

    @classmethod
    def assess_peer_review(cls, document):
        if not isinstance(document, dict):
            return "نامشخص"

        metadata = cls.get_metadata(document)

        keys = (
            "peer_reviewed",
            "is_peer_reviewed",
        )

        for container in (document, metadata):
            for key in keys:
                if key not in container:
                    continue

                value = container[key]

                if isinstance(value, bool):
                    return "داوری‌شده" if value else "داوری‌نشده"

                if isinstance(value, str):
                    normalized = value.strip().lower()

                    if normalized in (
                        "true",
                        "yes",
                        "1",
                        "reviewed",
                    ):
                        return "داوری‌شده"

                    if normalized in (
                        "false",
                        "no",
                        "0",
                        "not reviewed",
                    ):
                        return "داوری‌نشده"

        return "نامشخص"

    @classmethod
    def evaluate(cls, hit):
        if not isinstance(hit, dict):
            hit = {}

        document = hit.get("document", {})

        if not isinstance(document, dict):
            document = {}

        source_type, source_category = cls.classify_source(document)

        metadata_result = cls.assess_metadata(document)
        reference_result = cls.assess_references(document)

        peer_review_status = cls.assess_peer_review(document)

        return {
            "source_type": source_type,
            "source_category": source_category,

            "metadata_score": metadata_result["metadata_score"],
            "metadata_completed": metadata_result["metadata_completed"],
            "metadata_total": metadata_result["metadata_total"],
            "missing_fields": metadata_result["missing_fields"],
            "metadata_checks": metadata_result["metadata_checks"],

            "peer_review_status": peer_review_status,

            "references_count": reference_result["references_count"],
            "references_available": reference_result["references_available"],
            "references_status": reference_result["references_status"],

            "scientific_validity_score": None,
            "scientific_validity_status": "هنوز ارزیابی نشده",
        }
