"""Simple English/Arabic translation layer.

How it works (easy to explain):
  * The chosen language is stored in the user's session ("en" or "ar").
  * Templates call t("key") and Python code calls translate("key", lang).
  * When the language is Arabic the page gets dir="rtl".
  * Book data in the database is English sample data; only the interface is translated.
"""
from flask import request, session

SUPPORTED = ("en", "ar")
DEFAULT = "ar"

STRINGS = {
    "en": {
        # --- general / navigation
        "site_name": "Smart Library",
        "faculty_name": "Faculty of Science · Menoufia University",
        "faculty_logo_alt": "Official Faculty of Science logo",
        "site_tagline": "AI Assistant for the University Library",
        "skip": "Skip to content",
        "nav_home": "Home", "nav_books": "Books", "nav_chat": "AI Assistant",
        "nav_pdf": "PDF Assistant", "nav_admin": "Admin", "nav_login": "Admin login",
        "nav_logout": "Log out", "nav_menu": "Menu", "other_language": "العربية",
        "footer_text": "Smart Library AI Assistant: a university library competition project.",
        "footer_demo": "Book records shown here are demonstration data, not the official library catalog.",
        # --- home
        "hero_title": "Find the right book, and the right shelf.",
        "hero_sub": "Search the library in your own words, ask the AI assistant, or upload a PDF and ask questions about it.",
        "search_placeholder": "Try: a beginner book about operating systems",
        "search_btn": "Search", "try_examples": "Try an example:",
        "ex1": "beginner book about operating systems", "ex2": "books to learn Python",
        "ex3": "cybersecurity for beginners",
        "assistant_title": "Ask the library assistant",
        "assistant_text": "The assistant answers from the library catalog. It recommends only books that exist in the database and shows their shelf location. It never invents titles or locations.",
        "assistant_cta": "Open the assistant", "pdf_cta": "Try the PDF assistant",
        "recommended": "Recommended books", "view_all": "View all books",
        "services_title": "Library services",
        "svc1_t": "Smart book search", "svc1_d": "Search by meaning, not only by exact words. Arabic and English queries are supported.",
        "svc2_t": "Shelf locator", "svc2_d": "Every book shows its library section and shelf number.",
        "svc3_t": "AI chat assistant", "svc3_d": "Ask for recommendations or explanations. Answers are separated into catalog facts and general knowledge.",
        "svc4_t": "PDF study assistant", "svc4_d": "Upload a lecture or paper, ask questions, and see the exact excerpts used.",
        # --- books
        "books_title": "Library catalog", "filter_category": "Category", "filter_all": "All categories",
        "filter_avail": "Availability", "avail_any": "Any", "avail_yes": "Available", "avail_no": "Borrowed",
        "search_mode": "Search type", "mode_smart": "Smart (meaning)", "mode_keyword": "Keyword only",
        "results_count": "{n} result(s)", "results_for": "{n} result(s) for “{q}”",
        "no_results": "No books found. Try different words, or clear the filters.",
        "method_semantic": "Smart search (meaning + keywords)",
        "method_keyword": "Keyword search",
        "method_all": "All books",
        "semantic_unavailable": "Smart search is not ready yet, so keyword search was used. It may need a moment to load.",
        "relevance": "Relevance", "clear_filters": "Clear", "searching": "Searching…",
        "available": "Available", "borrowed": "Borrowed", "shelf": "Shelf", "section": "Section",
        "year": "Year", "details": "Details", "location": "Location",
        "book_details": "Book details", "subject": "Subject", "keywords": "Keywords", "back": "Back to catalog",
        "where_to_find": "Where to find it",
        "category": "Category", "author": "Author", "description": "Description",
        # --- chat
        "chat_title": "AI Library Assistant",
        "chat_intro": "Ask about books, topics or the library. Book information always comes from the catalog.",
        "chat_placeholder": "Type your question…", "send": "Send", "new_chat": "New conversation",
        "thinking": "Thinking…", "chat_error": "Something went wrong. Please try again.",
        "status_gemini": "AI answers: Gemini is connected",
        "status_fallback": "AI answers: not configured. Catalog matches only",
        "library_refs": "Books from the library catalog",
        "chat_example1": "I need a beginner book about Python.",
        "chat_example2": "Where can I find books about computer networks?",
        "chat_example3": "Explain the difference between TCP and UDP.",
        "chat_example4": "Which books can help me study calculus?",
        "chat_empty": "Start by asking a question or pick an example.",
        "you": "You", "assistant": "Assistant",
        "err_empty_message": "Please type a question.",
        "err_message_long": "The message is too long (maximum {n} characters).",
        "err_rate": "Too many requests. Please wait a moment and try again.",
        # --- chat / pdf answers produced by the server
        "general_label_chat": "General explanation (not from the library catalog):",
        "general_label_pdf": "General explanation (not from the document):",
        "chat_fb_found": "I found {n} book(s) in the library catalog that match your question:",
        "chat_fb_none": "I could not find a matching book in the library catalog.",
        "chat_fb_note": "AI answer generation is not available, so only catalog matches are shown. Explanations of general topics need the AI service.",
        "llm_not_configured": "The AI service is not configured on this server.",
        "llm_err_auth": "The AI service rejected the API key. Please check GEMINI_API_KEY.",
        "llm_err_model": "The configured AI model was not found. Please check GEMINI_MODEL.",
        "llm_err_quota": "The AI service is busy or its free quota is used up. Please try again later.",
        "llm_err_timeout": "The AI service took too long to respond.",
        "llm_err_network": "Could not reach the AI service. Check the internet connection.",
        "llm_err_server": "The AI service had a temporary problem.",
        "llm_err_blocked": "The AI service declined to answer this request.",
        "llm_err_unknown": "The AI service returned an unexpected response.",
        # --- pdf
        "pdf_title": "PDF Study Assistant",
        "pdf_intro": "Upload a PDF (text-based, up to {mb} MB). Ask questions and see the exact excerpts used. Answers must come from the document; if the answer is not there, the assistant says so.",
        "choose_file": "Choose a PDF file", "upload": "Upload and analyze", "uploading": "Reading the PDF…",
        "uploaded_ok": "Document ready: {pages} pages, {chunks} sections.",
        "your_docs": "Your documents (this session)", "no_docs": "No document uploaded yet.",
        "ask_placeholder": "Ask a question about the document…", "ask": "Ask", "summarize": "Summarize document",
        "delete": "Delete", "excerpts": "Excerpts used", "page": "Page", "source_doc": "From the document",
        "pdf_not_found": "I could not find the answer in this document.",
        "pdf_fb_note": "AI answer generation is not available, so the most relevant excerpts are shown instead.",
        "pdf_fb_summary": "A summary needs the AI service. Here is the beginning of the document instead.",
        "pdf_retrieval_semantic": "Retrieval: semantic search", "pdf_retrieval_keyword": "Retrieval: keyword matching",
        "injection_warning": "This document contains text that looks like instructions to an AI. It was treated as plain content and ignored.",
        "pdf_select_doc": "Select a document first.",
        "pdf_err_type": "Only PDF files are accepted.",
        "pdf_err_signature": "This file is not a valid PDF.",
        "pdf_err_size": "The file is too large (maximum {mb} MB).",
        "pdf_err_empty": "The file is empty.",
        "pdf_err_corrupt": "The PDF could not be read. It may be damaged.",
        "pdf_err_encrypted": "Password-protected PDFs are not supported.",
        "pdf_err_no_text": "No text could be extracted. Scanned PDFs (images) are not supported.",
        "pdf_err_pages": "The PDF has too many pages (maximum {n}).",
        "pdf_err_large": "The document contains too much text to process.",
        "pdf_err_missing": "Document not found. It may have expired. Please upload it again.",
        "pdf_err_question": "Please type a question.",
        "pdf_deleted": "Document deleted.",
        # --- admin
        "admin_title": "Admin dashboard", "login_title": "Administrator login",
        "username": "Username", "password": "Password", "login_btn": "Log in",
        "login_failed": "Incorrect username or password.",
        "login_locked": "Too many failed attempts. Try again in a few minutes.",
        "logged_out": "You have been logged out.", "login_required": "Please log in to continue.",
        "no_admin_hint": "No administrator exists yet. Run: python create_admin.py",
        "total_books": "Total books", "available_books": "Available", "borrowed_books": "Borrowed",
        "by_category": "Books by category", "add_book": "Add book", "edit_book": "Edit book",
        "actions": "Actions", "edit": "Edit", "confirm_delete": "Delete this book permanently?",
        "save": "Save", "cancel": "Cancel", "saved": "Book saved.", "deleted": "Book deleted.",
        "form_errors": "Please correct the highlighted fields.",
        "f_title": "Title", "f_author": "Author", "f_description": "Description", "f_category": "Category",
        "f_subject": "Subject", "f_year": "Publication year", "f_available": "Availability",
        "f_section": "Library section", "f_shelf": "Shelf number", "f_keywords": "Keywords (comma-separated)",
        "err_required": "This field is required.", "err_too_long": "This value is too long.",
        "err_year": "Enter a valid year.",
        "admin_search": "Filter by title or author",
        # --- errors
        "err_404_t": "Page not found", "err_404_d": "The page you asked for does not exist.",
        "err_500_t": "Something went wrong", "err_500_d": "An unexpected error occurred. Please try again.",
        "err_400_t": "Request rejected", "err_400_d": "The request could not be verified. Go back, reload the page and try again.",
        "err_413_t": "File too large", "err_413_d": "The uploaded file is larger than the allowed size.",
        "err_generic": "An unexpected error occurred.", "err_csrf": "Security check failed. Reload the page and try again.",
        "go_home": "Back to home", "loading": "Loading…",
    },
    "ar": {
        "site_name": "المكتبة الذكية",
        "faculty_name": "كلية العلوم · جامعة المنوفية",
        "faculty_logo_alt": "الشعار الرسمي لكلية العلوم",
        "site_tagline": "مساعد ذكي لمكتبة الجامعة",
        "skip": "تخطَّ إلى المحتوى",
        "nav_home": "الرئيسية", "nav_books": "الكتب", "nav_chat": "المساعد الذكي",
        "nav_pdf": "مساعد ملفات PDF", "nav_admin": "الإدارة", "nav_login": "دخول المشرف",
        "nav_logout": "تسجيل الخروج", "nav_menu": "القائمة", "other_language": "English",
        "footer_text": "مساعد المكتبة الذكي: مشروع لمسابقة مكتبة الجامعة.",
        "footer_demo": "سجلات الكتب المعروضة هنا بيانات تجريبية وليست فهرس المكتبة الرسمي.",
        "hero_title": "اعثر على الكتاب المناسب وعلى رفّه.",
        "hero_sub": "ابحث في المكتبة بكلماتك الخاصة، أو اسأل المساعد الذكي، أو ارفع ملف PDF واسأل عن محتواه.",
        "search_placeholder": "جرّب: كتاب للمبتدئين عن أنظمة التشغيل",
        "search_btn": "بحث", "try_examples": "جرّب مثالًا:",
        "ex1": "كتاب للمبتدئين عن أنظمة التشغيل", "ex2": "كتب لتعلم بايثون",
        "ex3": "الأمن السيبراني للمبتدئين",
        "assistant_title": "اسأل مساعد المكتبة",
        "assistant_text": "يجيب المساعد اعتمادًا على فهرس المكتبة. لا يوصي إلا بكتب موجودة في قاعدة البيانات ويعرض مكان رفّها، ولا يخترع عناوين أو أماكن.",
        "assistant_cta": "افتح المساعد", "pdf_cta": "جرّب مساعد PDF",
        "recommended": "كتب مقترحة", "view_all": "عرض كل الكتب",
        "services_title": "خدمات المكتبة",
        "svc1_t": "بحث ذكي عن الكتب", "svc1_d": "ابحث بالمعنى وليس بالكلمات الحرفية فقط. يدعم الاستعلامات بالعربية والإنجليزية.",
        "svc2_t": "تحديد مكان الرف", "svc2_d": "يعرض كل كتاب قسم المكتبة ورقم الرف.",
        "svc3_t": "مساعد محادثة ذكي", "svc3_d": "اطلب توصيات أو شرحًا. تُفصل الإجابة بين معلومات الفهرس والمعرفة العامة.",
        "svc4_t": "مساعد دراسة ملفات PDF", "svc4_d": "ارفع محاضرة أو بحثًا، واسأل، وشاهد المقاطع الدقيقة المستخدمة في الإجابة.",
        "books_title": "فهرس المكتبة", "filter_category": "التصنيف", "filter_all": "كل التصنيفات",
        "filter_avail": "التوفر", "avail_any": "الكل", "avail_yes": "متاح", "avail_no": "مُعار",
        "search_mode": "نوع البحث", "mode_smart": "ذكي (بالمعنى)", "mode_keyword": "كلمات مفتاحية فقط",
        "results_count": "{n} نتيجة", "results_for": "{n} نتيجة للبحث عن «{q}»",
        "no_results": "لم يتم العثور على كتب. جرّب كلمات أخرى أو أزل عوامل التصفية.",
        "method_semantic": "بحث ذكي (المعنى + الكلمات)",
        "method_keyword": "بحث بالكلمات المفتاحية",
        "method_all": "كل الكتب",
        "semantic_unavailable": "البحث الذكي غير جاهز بعد، لذلك استُخدم البحث بالكلمات. قد يحتاج إلى لحظات للتحميل.",
        "relevance": "درجة الصلة", "clear_filters": "مسح", "searching": "جارٍ البحث…",
        "available": "متاح", "borrowed": "مُعار", "shelf": "الرف", "section": "القسم",
        "year": "السنة", "details": "التفاصيل", "location": "الموقع",
        "book_details": "تفاصيل الكتاب", "subject": "الموضوع", "keywords": "الكلمات المفتاحية", "back": "العودة إلى الفهرس",
        "where_to_find": "مكان الكتاب",
        "category": "التصنيف", "author": "المؤلف", "description": "الوصف",
        "chat_title": "مساعد المكتبة الذكي",
        "chat_intro": "اسأل عن الكتب أو المواضيع أو المكتبة. معلومات الكتب تأتي دائمًا من الفهرس.",
        "chat_placeholder": "اكتب سؤالك…", "send": "إرسال", "new_chat": "محادثة جديدة",
        "thinking": "جارٍ التفكير…", "chat_error": "حدث خطأ ما. حاول مرة أخرى.",
        "status_gemini": "إجابات الذكاء الاصطناعي: Gemini متصل",
        "status_fallback": "إجابات الذكاء الاصطناعي: غير مُفعّلة. تُعرض نتائج الفهرس فقط",
        "library_refs": "كتب من فهرس المكتبة",
        "chat_example1": "أحتاج كتابًا للمبتدئين عن بايثون.",
        "chat_example2": "أين أجد كتبًا عن شبكات الحاسوب؟",
        "chat_example3": "اشرح الفرق بين TCP و UDP.",
        "chat_example4": "ما الكتب التي تساعدني على دراسة التفاضل والتكامل؟",
        "chat_empty": "ابدأ بطرح سؤال أو اختر مثالًا.",
        "you": "أنت", "assistant": "المساعد",
        "err_empty_message": "يرجى كتابة سؤال.",
        "err_message_long": "الرسالة طويلة جدًا (الحد الأقصى {n} حرف).",
        "err_rate": "طلبات كثيرة. انتظر قليلًا ثم حاول مجددًا.",
        "general_label_chat": "شرح عام (ليس من فهرس المكتبة):",
        "general_label_pdf": "شرح عام (ليس من المستند):",
        "chat_fb_found": "وجدت {n} كتابًا في فهرس المكتبة يطابق سؤالك:",
        "chat_fb_none": "لم أجد كتابًا مطابقًا في فهرس المكتبة.",
        "chat_fb_note": "توليد الإجابات بالذكاء الاصطناعي غير متاح، لذلك تُعرض نتائج الفهرس فقط. شرح المواضيع العامة يحتاج إلى خدمة الذكاء الاصطناعي.",
        "llm_not_configured": "خدمة الذكاء الاصطناعي غير مُهيّأة على هذا الخادم.",
        "llm_err_auth": "رفضت خدمة الذكاء الاصطناعي مفتاح API. تحقق من GEMINI_API_KEY.",
        "llm_err_model": "لم يتم العثور على نموذج الذكاء الاصطناعي المحدد. تحقق من GEMINI_MODEL.",
        "llm_err_quota": "الخدمة مشغولة أو انتهت الحصة المجانية. حاول لاحقًا.",
        "llm_err_timeout": "استغرقت الخدمة وقتًا طويلًا في الرد.",
        "llm_err_network": "تعذّر الوصول إلى الخدمة. تحقق من اتصال الإنترنت.",
        "llm_err_server": "حدثت مشكلة مؤقتة في خدمة الذكاء الاصطناعي.",
        "llm_err_blocked": "رفضت الخدمة الإجابة عن هذا الطلب.",
        "llm_err_unknown": "أعادت الخدمة ردًا غير متوقع.",
        "pdf_title": "مساعد دراسة ملفات PDF",
        "pdf_intro": "ارفع ملف PDF نصيًا (حتى {mb} ميغابايت). اسأل وشاهد المقاطع المستخدمة. يجب أن تأتي الإجابات من المستند، وإن لم تكن فيه يقول المساعد ذلك.",
        "choose_file": "اختر ملف PDF", "upload": "رفع وتحليل", "uploading": "جارٍ قراءة الملف…",
        "uploaded_ok": "المستند جاهز: {pages} صفحة، {chunks} مقطع.",
        "your_docs": "مستنداتك (في هذه الجلسة)", "no_docs": "لم يتم رفع أي مستند بعد.",
        "ask_placeholder": "اسأل عن محتوى المستند…", "ask": "اسأل", "summarize": "لخّص المستند",
        "delete": "حذف", "excerpts": "المقاطع المستخدمة", "page": "صفحة", "source_doc": "من المستند",
        "pdf_not_found": "لم أجد الإجابة في هذا المستند.",
        "pdf_fb_note": "توليد الإجابات بالذكاء الاصطناعي غير متاح، لذلك تُعرض أكثر المقاطع صلة.",
        "pdf_fb_summary": "التلخيص يحتاج إلى خدمة الذكاء الاصطناعي. إليك بداية المستند بدلًا من ذلك.",
        "pdf_retrieval_semantic": "الاسترجاع: بحث دلالي", "pdf_retrieval_keyword": "الاسترجاع: مطابقة الكلمات",
        "injection_warning": "يحتوي المستند على نص يشبه تعليمات موجهة لنظام ذكاء اصطناعي. تم التعامل معه كمحتوى عادي وتجاهله.",
        "pdf_select_doc": "اختر مستندًا أولًا.",
        "pdf_err_type": "يُقبل ملفات PDF فقط.",
        "pdf_err_signature": "هذا الملف ليس PDF صالحًا.",
        "pdf_err_size": "الملف كبير جدًا (الحد الأقصى {mb} ميغابايت).",
        "pdf_err_empty": "الملف فارغ.",
        "pdf_err_corrupt": "تعذّرت قراءة ملف PDF. قد يكون تالفًا.",
        "pdf_err_encrypted": "ملفات PDF المحمية بكلمة مرور غير مدعومة.",
        "pdf_err_no_text": "تعذّر استخراج نص. ملفات PDF الممسوحة ضوئيًا (صور) غير مدعومة.",
        "pdf_err_pages": "عدد صفحات الملف كبير جدًا (الحد الأقصى {n}).",
        "pdf_err_large": "يحتوي المستند على نص أكثر من اللازم للمعالجة.",
        "pdf_err_missing": "المستند غير موجود وقد تنتهي صلاحيته. أعد رفعه.",
        "pdf_err_question": "يرجى كتابة سؤال.",
        "pdf_deleted": "تم حذف المستند.",
        "admin_title": "لوحة الإدارة", "login_title": "دخول المشرف",
        "username": "اسم المستخدم", "password": "كلمة المرور", "login_btn": "دخول",
        "login_failed": "اسم المستخدم أو كلمة المرور غير صحيحة.",
        "login_locked": "محاولات فاشلة كثيرة. حاول بعد بضع دقائق.",
        "logged_out": "تم تسجيل الخروج.", "login_required": "يرجى تسجيل الدخول للمتابعة.",
        "no_admin_hint": "لا يوجد مشرف بعد. شغّل: python create_admin.py",
        "total_books": "إجمالي الكتب", "available_books": "متاح", "borrowed_books": "مُعار",
        "by_category": "الكتب حسب التصنيف", "add_book": "إضافة كتاب", "edit_book": "تعديل كتاب",
        "actions": "إجراءات", "edit": "تعديل", "confirm_delete": "حذف هذا الكتاب نهائيًا؟",
        "save": "حفظ", "cancel": "إلغاء", "saved": "تم حفظ الكتاب.", "deleted": "تم حذف الكتاب.",
        "form_errors": "يرجى تصحيح الحقول المحددة.",
        "f_title": "العنوان", "f_author": "المؤلف", "f_description": "الوصف", "f_category": "التصنيف",
        "f_subject": "الموضوع", "f_year": "سنة النشر", "f_available": "التوفر",
        "f_section": "قسم المكتبة", "f_shelf": "رقم الرف", "f_keywords": "الكلمات المفتاحية (مفصولة بفواصل)",
        "err_required": "هذا الحقل مطلوب.", "err_too_long": "القيمة طويلة جدًا.",
        "err_year": "أدخل سنة صحيحة.",
        "admin_search": "تصفية بالعنوان أو المؤلف",
        "err_404_t": "الصفحة غير موجودة", "err_404_d": "الصفحة المطلوبة غير موجودة.",
        "err_500_t": "حدث خطأ ما", "err_500_d": "وقع خطأ غير متوقع. حاول مرة أخرى.",
        "err_400_t": "تم رفض الطلب", "err_400_d": "تعذّر التحقق من الطلب. ارجع وأعد تحميل الصفحة ثم حاول مجددًا.",
        "err_413_t": "الملف كبير جدًا", "err_413_d": "حجم الملف المرفوع أكبر من المسموح.",
        "err_generic": "وقع خطأ غير متوقع.", "err_csrf": "فشل التحقق الأمني. أعد تحميل الصفحة وحاول مجددًا.",
        "go_home": "العودة إلى الرئيسية", "loading": "جارٍ التحميل…",
    },
}

# Labels for the categories / sections used by the demonstration data.
CATEGORY_AR = {
    "Computer Science": "علوم الحاسوب", "Information Technology": "تقنية المعلومات",
    "Mathematics": "الرياضيات", "Physics": "الفيزياء", "Engineering": "الهندسة",
    "General Academic": "عام أكاديمي",
}
SECTION_AR = {
    "Section A - Computing": "القسم A - الحوسبة", "Section B - IT": "القسم B - تقنية المعلومات",
    "Section C - Mathematics": "القسم C - الرياضيات", "Section D - Physics": "القسم D - الفيزياء",
    "Section E - Engineering": "القسم E - الهندسة", "Section F - General": "القسم F - عام",
}

# Strings the browser-side JavaScript needs.
JS_KEYS = (
    "send", "thinking", "chat_error", "you", "assistant", "library_refs", "chat_empty",
    "shelf", "available", "borrowed", "uploading", "uploaded_ok", "no_docs", "ask", "page",
    "excerpts", "pdf_select_doc", "delete", "summarize", "source_doc", "pdf_retrieval_semantic",
    "pdf_retrieval_keyword", "err_generic", "err_csrf", "searching", "loading", "confirm_delete",
    "details",
)


def current_lang():
    lang = session.get("lang", DEFAULT)
    return lang if lang in SUPPORTED else DEFAULT


def translate(key, lang=None, **kwargs):
    lang = lang or current_lang()
    text = STRINGS.get(lang, {}).get(key) or STRINGS[DEFAULT].get(key) or key
    return text.format(**kwargs) if kwargs else text


def category_label(value, lang=None):
    lang = lang or current_lang()
    return CATEGORY_AR.get(value, value) if lang == "ar" else value


def section_label(value, lang=None):
    lang = lang or current_lang()
    return SECTION_AR.get(value, value) if lang == "ar" else value


def init_app(app):
    @app.context_processor
    def inject_i18n():
        lang = current_lang()
        return {
            "t": lambda key, **kw: translate(key, lang, **kw),
            "lang": lang,
            "dir": "rtl" if lang == "ar" else "ltr",
            "category_label": lambda v: category_label(v, lang),
            "section_label": lambda v: section_label(v, lang),
            "js_strings": {k: translate(k, lang) for k in JS_KEYS},
        }
