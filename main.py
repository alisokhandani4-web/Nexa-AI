import os



import re



from pathlib import Path



from collections import Counter



from itertools import combinations



from datetime import datetime, timezone







import requests



from dotenv import load_dotenv



from core.config import ConfigManager

from core.history import HistoryManager

from core.reports import ReportManager

from core.logger import NexaLogger
from core.diagnostics import NexaDiagnostics
from core.backup import BackupManager











# ==========================================



# NEXA AI 4.0 - CONFIGURATION



# ==========================================







load_dotenv()







API_KEY = os.getenv("MACHINE_LIBRARY_API_KEY")



API_URL = "https://api.machinelibrary.ai/v2/search/"







RESULT_LIMIT = 5



MAX_SNIPPETS_PER_SOURCE = 3



MAX_TEXT_LENGTH = 1200



MAX_KEYWORDS = 12







PROJECT_DIR = Path(__file__).resolve().parent

REPORT_DIR = PROJECT_DIR / "reports"



# Nexa Core services (all local and lightweight)

config_manager = ConfigManager()

history_manager = HistoryManager()

report_manager = ReportManager()

nexa_logger = NexaLogger()
diagnostics_manager = NexaDiagnostics()
backup_manager = BackupManager()











# ==========================================



# TEXT UTILITIES



# ==========================================







STOPWORDS = {



    "the", "and", "for", "are", "was", "were",



    "with", "this", "that", "from", "have", "has",



    "had", "not", "but", "their", "they", "them",



    "into", "about", "also", "can", "could", "would",



    "should", "will", "been", "being", "its", "our",



    "you", "your", "who", "what", "when", "where",



    "which", "while", "than", "then", "there", "these",



    "those", "such", "more", "most", "some", "many",



    "other", "each", "both", "between", "through",



    "using", "used", "use", "based", "study", "paper",



    "research", "results", "result", "one", "two",



    "first", "new", "very", "may", "might", "therefore",



    "however", "within", "from", "because", "after",



    "before", "whereas", "although", "while",







    "برای", "از", "به", "در", "با", "که", "این",



    "آن", "را", "و", "یا", "است", "بود", "شد",



    "می", "های", "یک", "تا", "بر", "هم", "اما",



    "اگر", "شود", "کرد", "دارد", "دارند", "بوده",



    "نیز", "هر", "همه", "چون", "باشد", "هست",



    "میباشد", "کرده", "شده", "هایی", "تر", "ترین",



}







WORD_PATTERN = re.compile(r"[a-zA-Zآ-ی]{3,}")







CONTRAST_MARKERS = [



    "however",



    "although",



    "whereas",



    "unlike",



    "in contrast",



    "on the other hand",



    "nevertheless",



    "but",



    "while",



    "اما",



    "برخلاف",



    "در مقابل",



    "با این حال",



    "در حالی که",



    "اگرچه",



    "ولی",



    "با وجود این",



]











def clean_text(value):



    if value is None:



        return "Not available"







    if isinstance(value, str):



        value = value.strip()



        return value if value else "Not available"







    return str(value)











def get_authors(authors):



    if not authors:



        return "Not available"







    names = []







    for author in authors:



        if not isinstance(author, dict):



            continue







        given = author.get("given") or ""



        family = author.get("family") or ""







        name = f"{given} {family}".strip()







        if name:



            names.append(name)







    return ", ".join(names) if names else "Not available"











def get_publication_date(timestamp):



    if not timestamp:



        return "Not available"







    try:



        date = datetime.fromtimestamp(



            timestamp,



            tz=timezone.utc



        )



        return date.strftime("%Y-%m-%d")







    except (ValueError, TypeError, OSError):



        return "Not available"











def get_source(document):



    metadata = document.get("metadata") or {}



    links = metadata.get("links") or []







    for item in links:



        if isinstance(item, dict):



            url = item.get("url")







            if url:



                return url







    uris = document.get("uris") or []







    if uris:



        return uris[0]







    return "Not available"











def get_doi(document):



    uris = document.get("uris") or []







    for uri in uris:



        if isinstance(uri, str) and uri.startswith("doi://"):



            return uri.replace("doi://", "", 1)







    return "Not available"











def tokenize(text):



    words = WORD_PATTERN.findall(str(text).lower())







    return [



        word for word in words



        if word not in STOPWORDS



    ]











def extract_keywords(text):



    """Extract keywords using simple frequency counting."""







    return Counter(tokenize(text))











# ==========================================



# DOCUMENT TEXT EXTRACTION



# ==========================================







def get_document_text(hit):



    """Collect searchable text from a research document."""







    document = hit.get("document") or {}







    parts = [



        document.get("title") or "",



        document.get("abstract") or "",



    ]







    snippets = hit.get("snippets") or []







    for snippet in snippets:



        text = snippet.get("text") or ""







        if text:



            parts.append(text)







    return " ".join(parts)











# ==========================================



# RELEVANCE SCORING ENGINE



# ==========================================







def calculate_relevance(query, hit):



    """



    Estimate relevance using query keyword matches.







    Title matches have the highest weight.



    Abstract matches have medium weight.



    Snippet matches have lower weight.







    This is a text-matching score, not a semantic



    or scientific quality assessment.



    """







    query_terms = set(tokenize(query))







    if not query_terms:



        return {



            "score": 0.0,



            "matched": [],



            "missing": [],



        }







    document = hit.get("document") or {}







    title_words = tokenize(



        document.get("title") or ""



    )







    abstract_words = tokenize(



        document.get("abstract") or ""



    )







    snippet_words = []







    for snippet in hit.get("snippets") or []:



        snippet_words.extend(



            tokenize(snippet.get("text") or "")



        )







    title_counts = Counter(title_words)



    abstract_counts = Counter(abstract_words)



    snippet_counts = Counter(snippet_words)







    matched = []



    missing = []







    strengths = []







    for term in query_terms:



        title_count = title_counts[term]



        abstract_count = abstract_counts[term]



        snippet_count = snippet_counts[term]







        weighted_count = (



            title_count * 3



            + abstract_count * 2



            + snippet_count



        )







        if weighted_count > 0:



            matched.append(term)



        else:



            missing.append(term)







        strengths.append(



            min(weighted_count / 3, 1)



        )







    coverage = len(matched) / len(query_terms)







    average_strength = (



        sum(strengths) / len(strengths)



    )







    score = (



        coverage * 70



        + average_strength * 30



    )







    return {



        "score": round(score, 2),



        "matched": sorted(matched),



        "missing": sorted(missing),



    }











def show_relevance(query, hit):



    result = calculate_relevance(query, hit)







    print(



        f"\nRelevance score: "



        f"{result['score']:.2f}%"



    )







    if result["matched"]:



        print(



            "Matched keywords: "



            + ", ".join(result["matched"])



        )







    if result["missing"]:



        print(



            "Missing keywords: "



            + ", ".join(result["missing"])



        )







    return result











# ==========================================



# CONTRAST DETECTION



# ==========================================







def detect_contrast_sentences(hit):



    """



    Find sentences containing contrast markers.







    These sentences are candidates for human review.



    They do not automatically prove scientific disagreement.



    """







    document = hit.get("document") or {}







    texts = []







    abstract = document.get("abstract") or ""







    if abstract:



        texts.append(abstract)







    for snippet in hit.get("snippets") or []:



        text = snippet.get("text") or ""







        if text:



            texts.append(text)







    found = []







    for text in texts:



        sentences = re.split(



            r"(?<=[.!?؟])\s+|\n+",



            text



        )







        for sentence in sentences:



            sentence = sentence.strip()







            if len(sentence) < 25:



                continue







            lowered = sentence.lower()







            markers = [



                marker



                for marker in CONTRAST_MARKERS



                if marker in lowered



            ]







            if markers and sentence not in found:



                found.append(sentence)







    return found[:5]











# ==========================================



# DOCUMENT DISPLAY



# ==========================================







def show_document(hit, query=None):



    document = hit.get("document") or {}



    metadata = document.get("metadata") or {}







    print("\n" + "=" * 65)



    print("              NEXA AI - RESEARCH DETAILS")



    print("=" * 65)







    print("\nTITLE:")



    print(clean_text(document.get("title")))







    print("\nAUTHORS:")



    print(get_authors(document.get("authors")))







    print("\nPUBLICATION DATE:")



    print(get_publication_date(document.get("issued_at")))







    print("\nLANGUAGE:")



    languages = document.get("languages") or []



    print(", ".join(languages) if languages else "Not available")







    print("\nDOCUMENT TYPE:")



    print(clean_text(document.get("type")))







    print("\nJOURNAL:")



    print(clean_text(metadata.get("container_title")))







    print("\nPUBLISHER:")



    print(clean_text(metadata.get("publisher")))







    print("\nDOI:")



    print(get_doi(document))







    print("\nSOURCE:")



    print(get_source(document))







    if query:



        print("\nRESEARCH QUESTION MATCH:")



        show_relevance(query, hit)







    print("\nABSTRACT:")



    print(clean_text(document.get("abstract")))







    print("\n" + "-" * 65)



    print("RESEARCH TEXT")



    print("-" * 65)







    snippets = hit.get("snippets") or []







    if not snippets:



        print("No text snippets available.")







    for index, snippet in enumerate(snippets, start=1):



        field = clean_text(snippet.get("field"))



        text = snippet.get("text") or ""







        print(f"\nSection {index} - {field}")



        print("-" * 45)



        print(text)







    print("\n" + "=" * 65)











# ==========================================



# REPORT FILE MANAGEMENT



# ==========================================







def save_report(report, prefix="nexa_report"):



    try:



        REPORT_DIR.mkdir(parents=True, exist_ok=True)







        timestamp = datetime.now().strftime(



            "%Y%m%d_%H%M%S"



        )







        file_path = REPORT_DIR / (



            f"{prefix}_{timestamp}.txt"



        )







        file_path.write_text(



            report,



            encoding="utf-8"



        )







        return file_path







    except OSError as error:



        print(f"\n[FILE ERROR] {error}")



        return None











def show_report_result(report, prefix="nexa_report"):
    """Display a report and save it only when automatic saving is enabled."""

    print("\n" + "=" * 65)
    print("NEXA AI - REPORT CREATED")
    print("=" * 65)

    if config_manager.get("auto_save_reports", True):
        file_path = save_report(report, prefix)

        if file_path:
            print(f"\nSaved to: {file_path}")
            nexa_logger.info(f"Report saved: {file_path.name}")
        else:
            print("\nThe report could not be saved.")
    else:
        print("\nAutomatic report saving is disabled.")
        print("This report is displayed but will not be stored.")

    print("\nReport preview:")
    print("-" * 65)
    print(report[:2500])

    if len(report) > 2500:
        if config_manager.get("auto_save_reports", True):
            print("\nMore content is available in the report file.")
        else:
            print("\nPreview limited to 2500 characters.")

    print("\n" + "=" * 65)


# ==========================================



# SINGLE RESEARCH REPORT



# ==========================================



def build_research_report(query, hits):

    now = datetime.now(timezone.utc)

    report = []

    report.append("=" * 70)
    report.append("NEXA AI 4.0 - RESEARCH REPORT")
    report.append("Intelligence Beyond Limits")
    report.append("=" * 70)

    report.append(f"\nResearch question: {query}")
    report.append(
        f"Report date: {now.strftime('%Y-%m-%d %H:%M UTC')}"
    )
    report.append(f"Number of sources: {len(hits)}")

    report.append("\n" + "=" * 70)
    report.append("SOURCE ANALYSIS AND RELEVANCE")
    report.append("=" * 70)

    for index, hit in enumerate(hits, start=1):

        document = hit.get("document") or {}
        metadata = document.get("metadata") or {}

        keyword_info = calculate_relevance(query, hit)
        bm25_scores = hit.get("_nexa_scores") or {}

        report.append(f"\nSOURCE {index}")
        report.append("-" * 70)

        report.append(
            f"Title: {clean_text(document.get('title'))}"
        )

        report.append(
            f"Authors: {get_authors(document.get('authors'))}"
        )

        report.append(
            f"Publication date: "
            f"{get_publication_date(document.get('issued_at'))}"
        )

        report.append(
            f"Journal: {clean_text(metadata.get('container_title'))}"
        )

        report.append(f"DOI: {get_doi(document)}")
        report.append(f"Source: {get_source(document)}")

        # BM25 scores
        report.append(
            f"BM25 relevance score: "
            f"{bm25_scores.get('total', 0):.2f}%"
        )

        report.append(
            f"Title score: {bm25_scores.get('title', 0):.2f}%"
        )

        report.append(
            f"Abstract score: {bm25_scores.get('abstract', 0):.2f}%"
        )

        report.append(
            f"Content score: {bm25_scores.get('content', 0):.2f}%"
        )

        report.append(
            "Matched keywords: "
            + (
                ", ".join(keyword_info["matched"])
                if keyword_info["matched"]
                else "None"
            )
        )

        # Abstract
        report.append("\nABSTRACT:")
        report.append(
            clean_text(document.get("abstract"))
        )

        # Relevant extracts
        report.append("\nRELEVANT EXTRACTS:")

        snippets = hit.get("snippets") or []
        selected_snippets = snippets[:MAX_SNIPPETS_PER_SOURCE]

        if not selected_snippets:

            report.append("No relevant extracts available.")

        else:

            for snippet_index, snippet in enumerate(
                selected_snippets,
                start=1
            ):

                field = clean_text(snippet.get("field"))
                snippet_text = snippet.get("text") or ""

                if len(snippet_text) > MAX_TEXT_LENGTH:
                    snippet_text = (
                        snippet_text[:MAX_TEXT_LENGTH] + "..."
                    )

                report.append(
                    f"\nExtract {snippet_index} ({field}):"
                )

                report.append(
                    snippet_text if snippet_text
                    else "No text available."
                )

    # Report notes
    report.append("\n" + "=" * 70)
    report.append("REPORT NOTES")
    report.append("=" * 70)

    report.append(
        "BM25 scores are normalized relative to the highest "
        "score in the current result set. They are not absolute "
        "probabilities of relevance."
    )

    report.append(
        "A high relevance score does not prove that a "
        "source is scientifically reliable."
    )

    report.append(
        "This report organizes information retrieved "
        "from Machine Library."
    )

    report.append(
        "Extracts are source material, not independently "
        "verified conclusions."
    )

    report.append("\n" + "=" * 70)
    report.append("END OF REPORT")
    report.append("=" * 70)

    return "\n".join(report)












def generate_research_report(query, hits):



    print("\nPreparing research report...")







    report = build_research_report(query, hits)







    show_report_result(report)











# ==========================================



# ADVANCED COMPARISON ENGINE



# ==========================================







def compare_sources(hits, selected_numbers, query=""):



    """Compare selected documents using keyword analysis."""







    selected_hits = [



        hits[number - 1]



        for number in selected_numbers



    ]







    documents = []







    for hit in selected_hits:



        document = hit.get("document") or {}







        text = get_document_text(hit)



        keywords = extract_keywords(text)







        relevance = calculate_relevance(query, hit)







        documents.append({



            "title": clean_text(document.get("title")),



            "keywords": keywords,



            "abstract": clean_text(document.get("abstract")),



            "authors": get_authors(document.get("authors")),



            "source": get_source(document),



            "relevance": relevance,



            "contrast_sentences": detect_contrast_sentences(hit),



        })







    keyword_sets = [



        set(item["keywords"].keys())



        for item in documents



    ]







    common_keywords = set.intersection(*keyword_sets)







    report = []







    report.append("=" * 70)



    report.append("NEXA AI 4.0 - ADVANCED COMPARISON")



    report.append("Intelligence Beyond Limits")



    report.append("=" * 70)







    report.append(



        f"\nResearch question: "



        f"{query if query else 'Not provided'}"



    )







    report.append(



        f"Comparison date: "



        f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"



    )







    report.append(



        f"Number of compared sources: {len(documents)}"



    )







    # --------------------------------------



    # RELEVANCE SCORING



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("RESEARCH RELEVANCE SCORES")



    report.append("=" * 70)







    for index, item in enumerate(documents, start=1):



        relevance = item["relevance"]







        report.append(f"\nSOURCE {index}: {item['title']}")







        report.append(



            f"Relevance score: {relevance['score']:.2f}%"



        )







        report.append(



            "Matched keywords: "



            + (



                ", ".join(relevance["matched"])



                if relevance["matched"]



                else "None"



            )



        )







        report.append(



            "Missing keywords: "



            + (



                ", ".join(relevance["missing"])



                if relevance["missing"]



                else "None"



            )



        )







    # --------------------------------------



    # COMMON KEYWORDS



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("COMMON KEYWORDS")



    report.append("=" * 70)







    if common_keywords:



        common_frequency = Counter()







        for item in documents:



            for word in common_keywords:



                common_frequency[word] += item["keywords"][word]







        ordered_common = common_frequency.most_common(



            MAX_KEYWORDS



        )







        report.append(



            ", ".join(word for word, count in ordered_common)



        )







    else:



        report.append(



            "No common keywords were identified."



        )







    # --------------------------------------



    # SOURCE-SPECIFIC KEYWORDS



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("SOURCE-SPECIFIC KEYWORDS")



    report.append("=" * 70)







    for index, item in enumerate(documents, start=1):



        other_keywords = set()







        for other_index, other in enumerate(documents):



            if index - 1 != other_index:



                other_keywords.update(



                    other["keywords"].keys()



                )







        unique_keywords = (



            set(item["keywords"].keys()) - other_keywords



        )







        ordered_unique = [



            word



            for word, count in item["keywords"].most_common()



            if word in unique_keywords



        ][:MAX_KEYWORDS]







        report.append(



            f"\nSOURCE {index}: {item['title']}"



        )







        if ordered_unique:



            report.append(", ".join(ordered_unique))



        else:



            report.append(



                "No source-specific keywords identified."



            )







    # --------------------------------------



    # PAIRWISE KEYWORD SIMILARITY



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("PAIRWISE KEYWORD SIMILARITY")



    report.append("=" * 70)







    for first, second in combinations(



        range(len(documents)), 2



    ):



        set_a = keyword_sets[first]



        set_b = keyword_sets[second]







        union = set_a | set_b



        intersection = set_a & set_b







        if union:



            similarity = (



                len(intersection) / len(union) * 100



            )



        else:



            similarity = 0







        report.append(



            f"\nSource {first + 1} vs Source {second + 1}: "



            f"{similarity:.2f}%"



        )







        report.append(



            f"Shared keywords: {len(intersection)}"



        )







    # --------------------------------------



    # POSSIBLE CONTRASTS



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("POSSIBLE CONTRASTS FOR REVIEW")



    report.append("=" * 70)







    any_contrast = False







    for index, item in enumerate(documents, start=1):



        report.append(



            f"\nSOURCE {index}: {item['title']}"



        )







        sentences = item["contrast_sentences"]







        if sentences:



            any_contrast = True







            for sentence_index, sentence in enumerate(



                sentences,



                start=1



            ):



                report.append(



                    f"\nCandidate {sentence_index}:"



                )



                report.append(sentence)







        else:



            report.append(



                "No explicit contrast markers were detected."



            )







    if not any_contrast:



        report.append(



            "\nNo contrast-marker sentences were found "



            "in the retrieved text."



        )







    # --------------------------------------



    # SOURCE INFORMATION



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("SOURCE INFORMATION")



    report.append("=" * 70)







    for index, item in enumerate(documents, start=1):



        report.append(f"\nSOURCE {index}")



        report.append(f"Title: {item['title']}")



        report.append(f"Authors: {item['authors']}")



        report.append(f"Link: {item['source']}")







    # --------------------------------------



    # ANALYSIS LIMITATIONS



    # --------------------------------------







    report.append("\n" + "=" * 70)



    report.append("IMPORTANT ANALYSIS NOTES")



    report.append("=" * 70)







    report.append(



        "Relevance scoring is based on keyword matching "



        "and text frequency."



    )







    report.append(



        "Keyword similarity is not the same as semantic "



        "similarity or scientific agreement."



    )







    report.append(



        "Contrast markers identify sentences for human review. "



        "They do not prove that sources disagree."



    )







    report.append(



        "The system does not verify the scientific validity "



        "of claims or conclusions."



    )







    report.append(



        "A separate language model will be needed for "



        "deeper semantic reasoning."



    )







    report.append("\n" + "=" * 70)



    report.append("END OF COMPARISON")



    report.append("=" * 70)







    return "\n".join(report)











def start_comparison(hits, query=""):



    """Ask the user which search results should be compared."""







    if len(hits) < 2:



        print("\nAt least two sources are required.")



        return







    print("\nAvailable sources:")







    for index, hit in enumerate(hits, start=1):



        document = hit.get("document") or {}







        print(



            f"{index}. "



            f"{clean_text(document.get('title'))}"



        )







        if query:



            relevance = calculate_relevance(query, hit)







            print(



                f"   Relevance: {relevance['score']:.2f}%"



            )







    print("\nEnter at least two source numbers.")



    print("Example: 1,2,3")







    choice = input(



        "\nSources to compare: "



    ).strip()







    try:



        selected_numbers = [



            int(number.strip())



            for number in choice.split(",")



            if number.strip()



        ]







        selected_numbers = list(



            dict.fromkeys(selected_numbers)



        )







        if len(selected_numbers) < 2:



            print("\nPlease select at least two sources.")



            return







        if any(



            number < 1 or number > len(hits)



            for number in selected_numbers



        ):



            print("\nOne or more source numbers are invalid.")



            return







        selected_numbers.sort()







        print("\nPreparing advanced comparison...")







        report = compare_sources(



            hits,



            selected_numbers,



            query



        )







        show_report_result(



            report,



            prefix="nexa_advanced_comparison"



        )







    except ValueError:



        print(



            "\nInvalid input. Use numbers separated by commas."



        )











# ==========================================



# SEARCH ENGINE



# ==========================================







def search_research(query, limit=None):
    if limit is None:
        limit = config_manager.get("max_search_results", RESULT_LIMIT)

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = RESULT_LIMIT

    # Keep API requests within the range exposed by the settings menu.
    limit = max(1, min(limit, 20))





    if not API_KEY:



        print("\n[ERROR] API key not found.")



        print("Check your .env file.")



        return







    headers = {



        "X-Api-Key": API_KEY,



        "Content-Type": "application/json",



    }







    payload = {



        "query": query,



        "limit": limit,



    }







    try:



        print("\nSearching research sources...")







        response = requests.post(



            API_URL,



            headers=headers,



            json=payload,



            timeout=30



        )







        response.raise_for_status()







        data = response.json()



        hits = data.get("hits") or []



        # Save every completed search locally, including searches with zero results.

        if config_manager.get("history_enabled", True):

            history_manager.add(query, len(hits))

        nexa_logger.info(

            f"Research search completed. Results: {len(hits)}"

        )



        if not hits:



            print("\nNo results found.")



            return







        print(f"\nFound {len(hits)} result(s):\n")







        for index, hit in enumerate(hits, start=1):



            document = hit.get("document") or {}







            title = clean_text(document.get("title"))



            authors = get_authors(



                document.get("authors")



            )







            languages = document.get("languages") or []







            relevance = calculate_relevance(query, hit)







            print(f"{index}. {title}")



            print(f"   Authors: {authors}")







            print(



                "   Language: "



                + (



                    ", ".join(languages)



                    if languages



                    else "Unknown"



                )



            )







            print(



                f"   Relevance: {relevance['score']:.2f}%"



            )







            print("-" * 65)







        while True:



            choice = input(



                "\nSelect a result number, R for report, "



                "C for advanced comparison, "



                "or 0 to return: "



            ).strip().lower()







            if choice == "0":



                return







            if choice == "r":



                generate_research_report(query, hits)



                return







            if choice == "c":



                start_comparison(hits, query)



                return







            if not choice.isdigit():



                print("Please enter a valid option.")



                continue







            selected = int(choice)







            if 1 <= selected <= len(hits):



                show_document(



                    hits[selected - 1],



                    query



                )



                return







            print("Invalid result number.")







    except requests.exceptions.HTTPError as error:



        status = error.response.status_code







        print(f"\n[HTTP ERROR] Status: {status}")







        if status == 401:



            print("Invalid or unauthorized API key.")



        elif status == 402:



            print("Your account may need credits.")



        elif status == 403:



            print("Access is not permitted.")



        elif status == 429:



            print("Too many requests. Try again later.")



        else:



            print(error)







    except requests.exceptions.Timeout:



        print("\n[ERROR] Request timed out.")







    except requests.exceptions.RequestException as error:



        print(f"\n[ERROR] Connection problem: {error}")







    except ValueError:



        print("\n[ERROR] Invalid JSON response.")











# ==========================================

# NEXA CORE - LOCAL MANAGEMENT MENUS

# ==========================================



def show_history_menu():

    """Display locally saved research history."""

    print("\nNEXA AI - SEARCH HISTORY")

    history_manager.show(limit=50)





def show_reports_menu():

    """List saved reports and optionally open one."""

    reports = report_manager.list_reports()



    report_manager.show_reports()



    if not reports:

        return



    choice = input(

        "\nEnter a report number to read, or 0 to return: "

    ).strip()



    if choice == "0":

        return



    if not choice.isdigit():

        print("Please enter a valid report number.")

        return



    index = int(choice)



    if not 1 <= index <= len(reports):

        print("Invalid report number.")

        return



    try:

        content = report_manager.read_report(reports[index - 1].name)

        if content is not None:

            print("\n" + "=" * 65)

            print(reports[index - 1].name)

            print("=" * 65)

            print(content[:6000])



            if len(content) > 6000:

                print("\n[Preview limited. Open the report file for the full content.]")



            print("=" * 65)



            nexa_logger.info(

                f"Report opened: {reports[index - 1].name}"

            )



    except (OSError, ValueError) as error:

        nexa_logger.error(f"Could not read report: {error}")

        print(f"[REPORT ERROR] {error}")





# ==========================================

def show_settings_menu():
    """View and update Nexa AI settings locally."""

    while True:
        print("\n" + "=" * 55)
        print("NEXA AI - SETTINGS")
        print("=" * 55)
        print("1. View current settings")
        print(
            "2. Change maximum search results "
            f"(current: {config_manager.get('max_search_results', RESULT_LIMIT)})"
        )
        print(
            "3. Toggle search history "
            f"(currently: {'ON' if config_manager.get('history_enabled', True) else 'OFF'})"
        )
        print(
            "4. Toggle automatic report saving "
            f"(currently: {'ON' if config_manager.get('auto_save_reports', True) else 'OFF'})"
        )
        print("5. Reset settings to defaults")
        print("0. Back to main menu")

        choice = input("\nChoose a settings option: ").strip()

        if choice == "0":
            return

        elif choice == "1":
            config_manager.show()

        elif choice == "2":
            raw_value = input("\nEnter maximum search results (1-20): ").strip()
            try:
                value = int(raw_value)
                if not 1 <= value <= 20:
                    print("[INPUT ERROR] Enter a number from 1 to 20.")
                    continue
                config_manager.set("max_search_results", value)
                nexa_logger.info(f"Maximum search results changed to {value}.")
                print(f"[SAVED] Maximum search results: {value}")
            except ValueError:
                print("[INPUT ERROR] Please enter a whole number.")
            except OSError as error:
                nexa_logger.error(f"Could not save settings: {error}")
                print(f"[SETTINGS ERROR] Could not save settings: {error}")

        elif choice == "3":
            current = bool(config_manager.get("history_enabled", True))
            new_value = not current
            try:
                config_manager.set("history_enabled", new_value)
                nexa_logger.info(
                    f"Search history {'enabled' if new_value else 'disabled'}."
                )
                print(
                    "[SAVED] Search history is now "
                    + ("ON." if new_value else "OFF.")
                )
            except OSError as error:
                nexa_logger.error(f"Could not save settings: {error}")
                print(f"[SETTINGS ERROR] Could not save settings: {error}")

        elif choice == "4":
            current = bool(config_manager.get("auto_save_reports", True))
            new_value = not current
            try:
                config_manager.set("auto_save_reports", new_value)
                nexa_logger.info(
                    "Automatic report saving "
                    + ("enabled." if new_value else "disabled.")
                )
                print(
                    "[SAVED] Automatic report saving is now "
                    + ("ON." if new_value else "OFF.")
                )
            except OSError as error:
                nexa_logger.error(f"Could not save settings: {error}")
                print(f"[SETTINGS ERROR] Could not save settings: {error}")

        elif choice == "5":
            confirm = input("\nReset all settings to defaults? (y/n): ").strip().lower()
            if confirm == "y":
                try:
                    config_manager.reset()
                    nexa_logger.info("Application settings reset to defaults.")
                    print("[SAVED] Settings restored to defaults.")
                except OSError as error:
                    nexa_logger.error(f"Could not reset settings: {error}")
                    print(f"[SETTINGS ERROR] Could not reset settings: {error}")
            else:
                print("Reset cancelled.")

        else:
            print("[INPUT ERROR] Please choose a listed option.")




# ==========================================
# SYSTEM DIAGNOSTICS
# ==========================================

def show_diagnostics_menu():
    """Run the local Nexa AI system diagnostics."""
    print("\nStarting Nexa AI diagnostics...")
    try:
        passed = diagnostics_manager.run()
        if passed:
            nexa_logger.info("System diagnostics completed successfully.")
            print("\n[OK] All diagnostic checks passed.")
        else:
            nexa_logger.warning("System diagnostics reported one or more failures.")
            print("\n[WARNING] Some diagnostic checks failed. Review the details above.")
    except Exception as error:
        nexa_logger.exception(f"Diagnostics failed: {error}")
        print(f"\n[DIAGNOSTICS ERROR] {error}")


# ==========================================
# BACKUP MANAGEMENT
# ==========================================

def _backup_display_name(backup_item):
    """Return a readable name for a backup item."""
    return Path(str(backup_item)).name


def show_backup_menu():
    """Create, list, verify, and restore local project data backups."""
    while True:
        print("\n" + "=" * 55)
        print("NEXA AI - BACKUP MANAGEMENT")
        print("=" * 55)
        print("1. Create a backup")
        print("2. List and verify backups")
        print("3. Restore a backup")
        print("0. Return to main menu")

        choice = input("\nChoose a backup option: ").strip()

        if choice == "0":
            return

        if choice == "1":
            try:
                result = backup_manager.create_backup()
                if result:
                    print(f"\n[BACKUP CREATED] {_backup_display_name(result)}")
                    nexa_logger.info(f"Backup created: {_backup_display_name(result)}")
                else:
                    print("\nBackup creation finished. Check the output above for its status.")
                    nexa_logger.info("Backup creation was requested.")
            except Exception as error:
                nexa_logger.exception(f"Backup creation failed: {error}")
                print(f"\n[BACKUP ERROR] {error}")

        elif choice in ("2", "3"):
            try:
                backups = backup_manager.list_backups()
                if not backups:
                    print("\nNo backups were found.")
                    continue

                print("\nAvailable backups:")
                for index, backup_item in enumerate(backups, start=1):
                    print(f"{index}. {_backup_display_name(backup_item)}")

                if choice == "2":
                    raw_index = input(
                        "\nEnter a backup number to verify, or 0 to return: "
                    ).strip()
                    if raw_index == "0":
                        continue
                    if not raw_index.isdigit():
                        print("Please enter a valid number.")
                        continue

                    index = int(raw_index)
                    if not 1 <= index <= len(backups):
                        print("Invalid backup number.")
                        continue

                    selected_backup = backups[index - 1]
                    print(f"\nVerifying {_backup_display_name(selected_backup)}...")
                    verified = backup_manager.verify_backup(selected_backup)
                    if verified:
                        print("\n[VERIFIED] Backup verification passed.")
                        nexa_logger.info(
                            f"Backup verified: {_backup_display_name(selected_backup)}"
                        )
                    else:
                        print("\n[WARNING] Backup verification did not pass.")
                        nexa_logger.warning(
                            f"Backup verification failed: {_backup_display_name(selected_backup)}"
                        )

                else:
                    raw_index = input(
                        "\nEnter a backup number to restore, or 0 to return: "
                    ).strip()
                    if raw_index == "0":
                        continue
                    if not raw_index.isdigit():
                        print("Please enter a valid number.")
                        continue

                    index = int(raw_index)
                    if not 1 <= index <= len(backups):
                        print("Invalid backup number.")
                        continue

                    selected_backup = backups[index - 1]
                    print("\nWARNING: Restoring replaces project data with data from")
                    print(f"the selected backup: {_backup_display_name(selected_backup)}")
                    print("Make sure Nexa AI is not running in another terminal.")
                    confirmation = input(
                        '\nType RESTORE exactly to continue: '
                    ).strip()

                    if confirmation != "RESTORE":
                        print("Restore cancelled.")
                        continue

                    restored = backup_manager.restore_backup(selected_backup)
                    if restored:
                        print("\n[RESTORE SUCCESS] Backup restoration completed.")
                        nexa_logger.info(
                            f"Backup restored: {_backup_display_name(selected_backup)}"
                        )
                    else:
                        print("\n[RESTORE WARNING] Review the restore output above.")
                        nexa_logger.warning(
                            f"Restore did not report success: {_backup_display_name(selected_backup)}"
                        )

            except Exception as error:
                nexa_logger.exception(f"Backup operation failed: {error}")
                print(f"\n[BACKUP ERROR] {error}")

        else:
            print("\nInvalid option. Please choose 0, 1, 2, or 3.")


# MAIN APPLICATION

# ==========================================



def main():
    print("=" * 65)
    print("                         NEXA AI")
    print("                Intelligence Beyond Limits")
    print("=" * 65)

    print("\nNexa Core 1.4 | Research Engine 4.0")
    nexa_logger.info("Nexa AI started.")

    while True:
        print("\n" + "-" * 65)
        print("NEXA AI - MAIN MENU")
        print("-" * 65)
        print("1. Research search")
        print("2. Search history")
        print("3. Saved reports")
        print("4. Settings")
        print("5. System diagnostics")
        print("6. Backup management")
        print("7. Exit")

        choice = input("\nChoose an option: ").strip()

        if choice == "1":
            query = input("\nEnter your research question: ").strip()
            if not query:
                print("Please enter a research question.")
                continue
            search_research(query)

        elif choice == "2":
            show_history_menu()

        elif choice == "3":
            show_reports_menu()

        elif choice == "4":
            show_settings_menu()

        elif choice == "5":
            show_diagnostics_menu()

        elif choice == "6":
            show_backup_menu()

        elif choice == "7":
            nexa_logger.info("Nexa AI shut down normally.")
            print("\nNexa AI shutting down. Goodbye!")
            break

        else:
            print("\nInvalid option. Please try again.")


if __name__ == "__main__":

    main()
