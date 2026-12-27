"""Four-language interface strings: English, Urdu, Arabic, Chinese.

One language at a time — never mixed labels. The user picks a language
from the selector at the top of the interface; the choice is persisted
in the browser and the whole UI (including voice) follows it.

Urdu and Arabic render right-to-left; English and Chinese left-to-right.
Translations use simple, everyday words.
"""

LANGUAGES = {
    "en": {"label": "English", "dir": "ltr", "voice": "en-US"},
    "ur": {"label": "اردو", "dir": "rtl", "voice": "ur-PK"},
    "ar": {"label": "العربية", "dir": "rtl", "voice": "ar-SA"},
    "zh": {"label": "中文", "dir": "ltr", "voice": "zh-CN"},
}

# English source string -> {ur, ar, zh}. Urdu is also passed at call sites
# in web.py for readability; this table is the single source for ar/zh
# and a completeness check for ur.
STRINGS = {
    "FREE MODE · $0 · offline": {
        "ur": "مفت موڈ · $0 · آف لائن",
        "ar": "الوضع المجاني · $0 · دون إنترنت",
        "zh": "免费模式 · $0 · 离线"},
    "BOOST MODE · your API key": {
        "ur": "بوسٹ موڈ · آپ کی API چابی",
        "ar": "وضع التعزيز · مفتاح API الخاص بك",
        "zh": "增强模式 · 你的 API 密钥"},
    "Log out": {"ur": "لاگ آؤٹ", "ar": "تسجيل الخروج", "zh": "退出登录"},
    "Log in": {"ur": "لاگ ان", "ar": "تسجيل الدخول", "zh": "登录"},
    "Log in with email": {
        "ur": "ای میل سے لاگ ان", "ar": "الدخول بالبريد الإلكتروني",
        "zh": "用邮箱登录"},
    "Guest mode": {"ur": "مہمان موڈ", "ar": "وضع الضيف", "zh": "访客模式"},
    "Send code": {"ur": "کوڈ بھیجیں", "ar": "إرسال الرمز", "zh": "发送验证码"},
    "Enter your email — we send a 6-digit code. No password needed.": {
        "ur": "اپنا ای میل لکھیں — ہم 6 ہندسوں کا کوڈ بھیجیں گے۔ پاس ورڈ کی ضرورت نہیں۔",
        "ar": "اكتب بريدك الإلكتروني — سنرسل رمزًا من 6 أرقام. لا حاجة لكلمة مرور.",
        "zh": "输入你的邮箱——我们会发送 6 位验证码。无需密码。"},
    "Continue as guest": {
        "ur": "مہمان کے طور پر جاری رکھیں", "ar": "المتابعة كضيف",
        "zh": "以访客身份继续"},
    "Login is saved in your Chrome for 30 days — next time you open ForwardForge, you are already logged in.": {
        "ur": "لاگ ان 30 دن کے لیے Chrome میں محفوظ رہے گا۔ اگلی بار آپ پہلے سے لاگ ان ہوں گے۔",
        "ar": "يُحفظ تسجيل الدخول في متصفحك لمدة 30 يومًا — في المرة القادمة ستكون مسجلًا بالفعل.",
        "zh": "登录状态会在浏览器中保存 30 天——下次打开时你已经登录了。"},
    "Enter the 6-digit code (expires in 10 minutes).": {
        "ur": "6 ہندسوں کا کوڈ لکھیں (10 منٹ میں ختم ہو جائے گا)۔",
        "ar": "اكتب الرمز المكوّن من 6 أرقام (ينتهي خلال 10 دقائق).",
        "zh": "输入 6 位验证码（10 分钟内有效）。"},
    "Verify & log in": {
        "ur": "تصدیق کریں اور لاگ ان کریں", "ar": "تحقق وسجّل الدخول",
        "zh": "验证并登录"},
    "Use a different email": {
        "ur": "دوسرا ای میل استعمال کریں", "ar": "استخدم بريدًا آخر",
        "zh": "使用其他邮箱"},
    "Code sent to": {"ur": "کوڈ بھیجا گیا", "ar": "أُرسل الرمز إلى", "zh": "验证码已发送至"},
    "check your inbox.": {
        "ur": "اپنا ان باکس دیکھیں۔", "ar": "تحقق من بريدك الوارد.",
        "zh": "请查看你的收件箱。"},
    "Demo mode: no email service is configured on this computer, so no email was sent. Your code is in the local demo outbox and the server console. Configure SMTP (see README) for real email delivery.": {
        "ur": "ڈیمو موڈ: اس کمپیوٹر پر ای میل سروس مقرر نہیں، اس لیے کوئی ای میل نہیں بھیجی گئی۔ آپ کا کوڈ مقامی ڈیمو آؤٹ باکس اور سرور کنسول میں ہے۔ اصل ای میل کے لیے SMTP مقرر کریں۔",
        "ar": "الوضع التجريبي: لا توجد خدمة بريد مُعدّة على هذا الجهاز، فلم يُرسل أي بريد. رمزك موجود في صندوق الصادر التجريبي المحلي ووحدة تحكم الخادم. اضبط SMTP لإرسال بريد حقيقي.",
        "zh": "演示模式：此电脑未配置邮件服务，因此没有发送邮件。你的验证码在本地演示发件箱和服务器控制台中。配置 SMTP 后可发送真实邮件。"},
    "Demo outbox": {"ur": "ڈیمو آؤٹ باکس", "ar": "صندوق الصادر التجريبي", "zh": "演示发件箱"},
    "Local demo only — no email was sent.": {
        "ur": "صرف مقامی ڈیمو — کوئی ای میل نہیں بھیجی گئی۔",
        "ar": "تجربة محلية فقط — لم يُرسل أي بريد.",
        "zh": "仅本地演示——没有发送邮件。"},
    "Back to login": {"ur": "لاگ ان پر واپس", "ar": "عودة إلى تسجيل الدخول", "zh": "返回登录"},
    "Real email delivery is configured; codes go to inboxes, not here.": {
        "ur": "اصل ای میل ترسیل مقرر ہے؛ کوڈ ان باکس میں جاتے ہیں، یہاں نہیں۔",
        "ar": "إرسال البريد الحقيقي مُعدّ؛ الرموز تصل إلى البريد الوارد، لا إلى هنا.",
        "zh": "已配置真实邮件发送；验证码会发到收件箱，不会显示在这里。"},
    # --- errors ---
    "Please enter a valid email address.": {
        "ur": "درست ای میل لکھیں۔", "ar": "يرجى كتابة بريد إلكتروني صحيح.",
        "zh": "请输入有效的邮箱地址。"},
    "Too many codes requested — wait 10 minutes and try again.": {
        "ur": "بہت زیادہ کوڈ مانگے گئے — 10 منٹ انتظار کر کے دوبارہ کوشش کریں۔",
        "ar": "طُلبت رموز كثيرة — انتظر 10 دقائق وحاول مجددًا.",
        "zh": "请求验证码次数过多——请等 10 分钟后再试。"},
    "Code expired — request a new one.": {
        "ur": "کوڈ ختم ہو گیا، نیا منگوائیں۔", "ar": "انتهت صلاحية الرمز — اطلب رمزًا جديدًا.",
        "zh": "验证码已过期——请重新获取。"},
    "Wrong code — check and try again.": {
        "ur": "غلط کوڈ — دیکھ کر دوبارہ کوشش کریں۔",
        "ar": "رمز خاطئ — تحقق وحاول مجددًا.", "zh": "验证码错误——请检查后重试。"},
    "Too many wrong attempts — request a new code.": {
        "ur": "بہت زیادہ غلط کوششیں — نیا کوڈ منگوائیں۔",
        "ar": "محاولات خاطئة كثيرة — اطلب رمزًا جديدًا.",
        "zh": "错误次数过多——请重新获取验证码。"},
    "Request a code first.": {
        "ur": "پہلے کوڈ منگوائیں۔", "ar": "اطلب رمزًا أولًا.", "zh": "请先获取验证码。"},
    # --- hero / composer ---
    "Assign one task. A whole agent team delivers it.": {
        "ur": "ایک کام دیں۔ پوری ایجنٹ ٹیم مکمل کرے گی۔",
        "ar": "كلّف بمهمة واحدة. وفريق كامل من الوكلاء ينجزها.",
        "zh": "交代一项任务，整个智能体团队为你完成。"},
    "Free Forward Deployed Engineer agent OS — planner, coders, computer-vision QA and deployer work in parallel, and nothing ships without your approval. Runs on your own PC.": {
        "ur": "مفت ایجنٹ نظام — منصوبہ ساز، کوڈر، کمپیوٹر وژن جانچ اور تعیناتی، سب متوازی، اور آپ کی منظوری کے بغیر کچھ شائع نہیں ہوتا۔ آپ کے اپنے کمپیوٹر پر چلتا ہے۔",
        "ar": "نظام وكلاء مجاني — المخطط والمبرمجون وفحص الرؤية الحاسوبية والنشر يعملون معًا، ولا يُنشر شيء دون موافقتك. يعمل على جهازك الخاص.",
        "zh": "免费智能体系统——规划、编程、计算机视觉检查和部署并行工作，未经你批准不会发布任何内容。在你自己的电脑上运行。"},
    "forever": {"ur": "ہمیشہ", "ar": "للأبد", "zh": "永久"},
    "No API key needed": {
        "ur": "API چابی درکار نہیں", "ar": "لا حاجة لمفتاح API", "zh": "无需 API 密钥"},
    "4 languages": {"ur": "چار زبانیں", "ar": "أربع لغات", "zh": "四种语言"},
    "Approval before deploy": {
        "ur": "تعیناتی سے پہلے منظوری", "ar": "الموافقة قبل النشر", "zh": "部署前需批准"},
    "Optional API boost": {
        "ur": "اختیاری API بوسٹ", "ar": "تعزيز API اختياري", "zh": "可选 API 增强"},
    "Give your team a task": {
        "ur": "اپنی ٹیم کو کام دیں", "ar": "كلّف فريقك بمهمة", "zh": "给你的团队一项任务"},
    "Write it like you would tell a manager — simple words are enough.": {
        "ur": "جیسے منیجر کو بتاتے ہیں ویسے لکھیں — سادہ الفاظ کافی ہیں۔",
        "ar": "اكتبها كما تخبر مديرًا — كلمات بسيطة تكفي.",
        "zh": "像告诉经理一样写——简单的话就够了。"},
    "Assign task": {"ur": "کام دیں", "ar": "كلّف بالمهمة", "zh": "分配任务"},
    "Auto-approve low-risk steps": {
        "ur": "کم خطرے والے قدم خود منظور",
        "ar": "الموافقة التلقائية على الخطوات قليلة الخطر",
        "zh": "自动批准低风险步骤"},
    "Stop voice": {"ur": "آواز روکیں", "ar": "إيقاف الصوت", "zh": "停止语音"},
    "Stop": {"ur": "روکیں", "ar": "إيقاف", "zh": "停止"},
    "Desktop notifications": {
        "ur": "ڈیسک ٹاپ اطلاعات", "ar": "إشعارات سطح المكتب", "zh": "桌面通知"},
    "Read summary aloud": {
        "ur": "خلاصہ سنائیں", "ar": "اقرأ الملخص بصوت عالٍ", "zh": "朗读摘要"},
    "Voice commands: say \"run task\", \"approve\" or \"clear\". High-risk steps always need your approval, even with auto-approve on.": {
        "ur": "آواز کے حکم: کہیں ”چلائیں“، ”منظوری“ یا ”صاف کریں“۔ اہم قدم ہمیشہ آپ کی منظوری مانگیں گے۔",
        "ar": "الأوامر الصوتية: قل «ابدأ» أو «وافق» أو «امسح». الخطوات عالية الخطر تحتاج دائمًا إلى موافقتك.",
        "zh": "语音命令：说“开始”“批准”或“清除”。高风险步骤始终需要你的批准。"},
    "run": {"ur": "چلائیں", "ar": "ابدأ", "zh": "运行"},
    "microphone": {"ur": "مائیک", "ar": "الميكروفون", "zh": "麦克风"},
    "focus task": {"ur": "کام خانہ", "ar": "خانة المهمة", "zh": "任务框"},
    "stop voice": {"ur": "آواز روکیں", "ar": "إيقاف الصوت", "zh": "停止语音"},
    # --- routines / upload / templates / history ---
    "One-click daily routines": {
        "ur": "ایک کلک روزانہ معمولات", "ar": "مهام يومية بنقرة واحدة",
        "zh": "一键日常任务"},
    "Morning report, job hunt, content pipeline, freelance ops — one click runs the whole preset.": {
        "ur": "صبح کی رپورٹ، نوکری تلاش، مواد پائپ لائن — ایک کلک سے پورا معمول چلے گا۔",
        "ar": "تقرير الصباح، البحث عن عمل، خط المحتوى — نقرة واحدة تشغّل كل شيء.",
        "zh": "晨间报告、求职、内容流水线——一键运行全部预设。"},
    "Give agents a file": {
        "ur": "ایجنٹوں کو فائل دیں", "ar": "أعطِ الوكلاء ملفًا", "zh": "给智能体一个文件"},
    "Drag & drop or click — CSV, JSON, text, code or image. Agents analyze it locally, free.": {
        "ur": "فائل یہاں چھوڑیں یا کلک کریں — تجزیہ مقامی اور مفت ہوگا۔",
        "ar": "اسحب وأفلت أو انقر — يحلّل الوكلاء الملف محليًا ومجانًا.",
        "zh": "拖放或点击——智能体在本地免费分析文件。"},
    "Drop file here or click to choose (max 10 MB)": {
        "ur": "فائل یہاں چھوڑیں یا کلک کریں (زیادہ سے زیادہ 10 ایم بی)",
        "ar": "أفلت الملف هنا أو انقر للاختيار (حتى 10 ميغابايت)",
        "zh": "将文件拖到这里或点击选择（最大 10 MB）"},
    "Uploaded file — agent analysis": {
        "ur": "اپ لوڈ فائل — ایجنٹ تجزیہ", "ar": "الملف المرفوع — تحليل الوكلاء",
        "zh": "已上传文件——智能体分析"},
    "Saved in your workspace uploads folder. Assign a task mentioning this file and agents will use it.": {
        "ur": "آپ کے ورک اسپیس میں محفوظ ہو گئی۔ اس فائل کا ذکر کر کے کام دیں، ایجنٹ استعمال کریں گے۔",
        "ar": "حُفظ في مجلد الرفع في مساحة عملك. كلّف بمهمة تذكر هذا الملف وسيستخدمه الوكلاء.",
        "zh": "已保存到你的工作区上传文件夹。在任务中提到此文件，智能体就会使用它。"},
    "Start from a template": {
        "ur": "تیار مثال سے شروع کریں", "ar": "ابدأ من قالب جاهز", "zh": "从模板开始"},
    "One click fills the task — for clinic, shop, school, freelancer and pharmacy.": {
        "ur": "ایک کلک سے کام بھر جائے گا — کلینک، دکان، اسکول، فری لانسر اور فارمیسی کے لیے۔",
        "ar": "نقرة واحدة تملأ المهمة — للعيادة والمتجر والمدرسة والمستقل والصيدلية.",
        "zh": "一键填入任务——适用于诊所、商店、学校、自由职业者和药房。"},
    "Recent tasks": {"ur": "حالیہ کام", "ar": "المهام الأخيرة", "zh": "最近的任务"},
    "Rerun any previous task in one click, or download its report.": {
        "ur": "کوئی بھی پچھلا کام ایک کلک سے دوبارہ چلائیں یا رپورٹ ڈاؤن لوڈ کریں۔",
        "ar": "أعد تشغيل أي مهمة سابقة بنقرة واحدة أو نزّل تقريرها.",
        "zh": "一键重跑之前的任务，或下载其报告。"},
    "Rerun": {"ur": "دوبارہ چلائیں", "ar": "إعادة التشغيل", "zh": "重新运行"},
    # --- run view ---
    "Status": {"ur": "حالت", "ar": "الحالة", "zh": "状态"},
    "Task": {"ur": "کام", "ar": "المهمة", "zh": "任务"},
    "subtasks done": {"ur": "ذیلی کام مکمل", "ar": "مهام فرعية منجزة", "zh": "个子任务完成"},
    "subtasks done.": {"ur": "ذیلی کام مکمل۔", "ar": "مهام فرعية منجزة.", "zh": "个子任务完成。"},
    "Report Markdown": {"ur": "رپورٹ Markdown", "ar": "تقرير Markdown", "zh": "Markdown 报告"},
    "Report HTML": {"ur": "رپورٹ HTML", "ar": "تقرير HTML", "zh": "HTML 报告"},
    "Your approval needed": {
        "ur": "آپ کی منظوری درکار ہے", "ar": "موافقتك مطلوبة", "zh": "需要你的批准"},
    "A high-risk step (deploy) is paused. Nothing ships without you.": {
        "ur": "ایک اہم قدم رکا ہوا ہے۔ آپ کے بغیر کچھ شائع نہیں ہوگا۔",
        "ar": "خطوة عالية الخطر (النشر) متوقفة. لا يُنشر شيء دونك.",
        "zh": "一个高风险步骤（部署）已暂停。未经你批准不会发布。"},
    "Approve deploy": {"ur": "منظوری دیں", "ar": "وافق على النشر", "zh": "批准部署"},
    "Your agent team": {"ur": "آپ کی ایجنٹ ٹیم", "ar": "فريق وكلائك", "zh": "你的智能体团队"},
    "Planner assigns, specialists work in parallel, vision verifies.": {
        "ur": "منصوبہ ساز کام بانٹتا ہے، ماہر متوازی کام کرتے ہیں، وژن جانچتا ہے۔",
        "ar": "المخطط يوزّع العمل، والمختصون يعملون معًا، والرؤية تتحقق.",
        "zh": "规划者分配任务，专家并行工作，视觉负责验证。"},
    "Plan map (dependency DAG)": {
        "ur": "منصوبے کا نقشہ", "ar": "خريطة الخطة", "zh": "计划图"},
    "Same row = runs in parallel. Arrows = must finish first.": {
        "ur": "ایک قطار = متوازی کام۔ تیر = پہلے مکمل ہونا ضروری۔",
        "ar": "نفس الصف = يعمل معًا. الأسهم = يجب أن ينتهي أولًا.",
        "zh": "同一行 = 并行运行。箭头 = 必须先完成。"},
    "Inter-agent messages": {
        "ur": "ایجنٹوں کے پیغامات", "ar": "رسائل الوكلاء", "zh": "智能体之间的消息"},
    "Work output": {"ur": "کام کا نتیجہ", "ar": "نتيجة العمل", "zh": "工作成果"},
    "Providers — free local, optional boost": {
        "ur": "فراہم کنندہ — مفت مقامی، اختیاری بوسٹ",
        "ar": "المزودون — محلي مجاني، تعزيز اختياري",
        "zh": "服务商——本地免费，可选增强"},
    # --- best page ---
    "Memory & rules — on your PC only": {
        "ur": "یادداشت اور اصول — صرف آپ کے پی سی پر",
        "ar": "الذاكرة والقواعد — على جهازك فقط", "zh": "记忆与规则——只在你的电脑上"},
    "No rules yet — add your first rule below.": {
        "ur": "ابھی کوئی اصول نہیں — نیچے پہلا اصول شامل کریں۔",
        "ar": "لا قواعد بعد — أضف أول قاعدة بالأسفل.", "zh": "还没有规则——在下方添加第一条。"},
    "Add rule": {"ur": "اصول شامل کریں", "ar": "أضف قاعدة", "zh": "添加规则"},
    "Rules are injected into every plan. Forget anytime — nothing leaves this PC in free mode.": {
        "ur": "اصول ہر منصوبے میں شامل ہوتے ہیں۔ جب چاہیں بھلا دیں۔ مفت موڈ میں کچھ اس پی سی سے باہر نہیں جاتا۔",
        "ar": "تُضاف القواعد إلى كل خطة. انسَها متى شئت — لا شيء يغادر هذا الجهاز في الوضع المجاني.",
        "zh": "规则会加入每个计划。随时可删除——免费模式下没有任何数据离开这台电脑。"},
    "Connector gallery — honest status": {
        "ur": "کنیکٹر گیلری — ایماندارانہ حالت",
        "ar": "معرض الموصلات — الحالة بصدق", "zh": "连接器库——真实状态"},
    "Deep research mode": {"ur": "گہری تحقیق موڈ", "ar": "وضع البحث العميق", "zh": "深度研究模式"},
    "Computer-use vision loop (safe)": {
        "ur": "کمپیوٹر وژن لوپ (محفوظ)", "ar": "حلقة الرؤية الحاسوبية (آمنة)",
        "zh": "计算机视觉循环（安全）"},
    "Synthetic screen check": {
        "ur": "مصنوعی اسکرین جانچ", "ar": "فحص شاشة تجريبي", "zh": "模拟屏幕检查"},
    "Back to command center": {
        "ur": "واپس مرکزی صفحے پر", "ar": "عودة إلى مركز التحكم", "zh": "返回指挥中心"},
    # --- footer / about ---
    "free for common people and society. Your data stays on your PC.": {
        "ur": "عام لوگوں اور معاشرے کے لیے مفت۔ آپ کا ڈیٹا آپ کے کمپیوٹر پر رہتا ہے۔",
        "ar": "مجاني للناس والمجتمع. بياناتك تبقى على جهازك.",
        "zh": "为普通人和社会免费提供。你的数据留在你的电脑上。"},
    "Created by": {"ur": "بنایا گیا از", "ar": "من إنشاء", "zh": "创作者"},
    "Senior Full-Stack AI Engineer (Islamabad)": {
        "ur": "سینئر فل اسٹیک اے آئی انجینئر (اسلام آباد)",
        "ar": "مهندس ذكاء اصطناعي أول (إسلام آباد)",
        "zh": "高级全栈 AI 工程师（伊斯兰堡）"},
    "About the creator": {
        "ur": "تخلیق کار کے بارے میں", "ar": "عن المنشئ", "zh": "关于创作者"},
    "A free Forward Deployed Engineer agent team for common people and society.": {
        "ur": "عام لوگوں اور معاشرے کے لیے مفت ایجنٹ ٹیم۔",
        "ar": "فريق وكلاء مجاني للناس والمجتمع.",
        "zh": "为普通人和社会提供的免费智能体团队。"},
    "Created by Ahmad Faraz Khan": {
        "ur": "تخلیق کار: احمد فراز خان", "ar": "من إنشاء أحمد فراز خان",
        "zh": "创作者：Ahmad Faraz Khan"},
    "Senior Full-Stack AI Engineer (Islamabad) — RAG and agentic AI, computer vision, LangGraph, MCP, FastAPI, Laravel, React. 100+ public AI projects and proof-of-work releases.": {
        "ur": "سینئر فل اسٹیک اے آئی انجینئر (اسلام آباد) — ایجنٹک اے آئی، کمپیوٹر وژن، اور سو سے زیادہ عوامی اے آئی پروجیکٹس۔",
        "ar": "مهندس ذكاء اصطناعي أول (إسلام آباد) — وكلاء الذكاء الاصطناعي والرؤية الحاسوبية وأكثر من 100 مشروع عام.",
        "zh": "高级全栈 AI 工程师（伊斯兰堡）——智能体 AI、计算机视觉，以及 100 多个公开 AI 项目。"},
    "Open ForwardForge": {
        "ur": "فارورڈ فورج کھولیں", "ar": "افتح ForwardForge", "zh": "打开 ForwardForge"},
    "Free forever on your PC and phone. Optional API boost only if you choose it. Your data stays yours.": {
        "ur": "پی سی اور فون پر ہمیشہ مفت۔ آپ کا ڈیٹا آپ کا ہی رہتا ہے۔",
        "ar": "مجاني للأبد على جهازك وهاتفك. بياناتك تبقى لك.",
        "zh": "在电脑和手机上永久免费。你的数据属于你。"},
    # --- placeholders / pwa banners ---
    "Build a clinic appointment reminder tool": {
        "ur": "کلینک اپائنٹمنٹ ریمائنڈر بنائیں",
        "ar": "ابنِ أداة تذكير بمواعيد العيادة", "zh": "做一个诊所预约提醒工具"},
    "Never publish without my approval": {
        "ur": "منظوری کے بغیر شائع نہ کریں", "ar": "لا تنشر دون موافقتي",
        "zh": "未经我批准不要发布"},
    "Update available": {
        "ur": "نئی اپڈیٹ موجود ہے", "ar": "يتوفر تحديث", "zh": "有可用更新"},
    "A new ForwardForge version is ready. Tap Update to reload with it — nothing changes without your tap.": {
        "ur": "نئی اپڈیٹ تیار ہے۔ اپڈیٹ دبائیں تو نیا ورژن چلے گا — آپ کے دبانے کے بغیر کچھ نہیں بدلے گا۔",
        "ar": "إصدار جديد جاهز. اضغط تحديث لإعادة التحميل به — لا يتغير شيء دون ضغطك.",
        "zh": "新版本已准备好。点击更新即可使用——未经你点击不会有任何改变。"},
    "Update": {"ur": "اپڈیٹ", "ar": "تحديث", "zh": "更新"},
    "Install ForwardForge AI": {
        "ur": "ForwardForge AI انسٹال کریں", "ar": "ثبّت ForwardForge AI",
        "zh": "安装 ForwardForge AI"},
    "Free app on your phone — works offline, no store needed.": {
        "ur": "فون پر مفت ایپ — آف لائن چلے گی، اسٹور کی ضرورت نہیں۔",
        "ar": "تطبيق مجاني على هاتفك — يعمل دون إنترنت، دون متجر.",
        "zh": "手机上的免费应用——可离线使用，无需应用商店。"},
    "Install": {"ur": "انسٹال", "ar": "تثبيت", "zh": "安装"},
    "Tap Share, then \"Add to Home Screen\" — free, no App Store.": {
        "ur": "شیئر دبائیں، پھر ہوم اسکرین پر شامل کریں — مفت، اسٹور کے بغیر۔",
        "ar": "اضغط مشاركة ثم «إضافة إلى الشاشة الرئيسية» — مجانًا، دون متجر.",
        "zh": "点击分享，然后“添加到主屏幕”——免费，无需应用商店。"},
}

# Template cards: label + task text per language.
TEMPLATE_STRINGS = {
    "clinic": {
        "label": {"en": "Clinic", "ur": "کلینک", "ar": "عيادة", "zh": "诊所"},
        "task": {"en": "Build a clinic appointment reminder tool",
                 "ur": "کلینک اپائنٹمنٹ ریمائنڈر بنائیں",
                 "ar": "ابنِ أداة تذكير بمواعيد العيادة",
                 "zh": "做一个诊所预约提醒工具"}},
    "shop": {
        "label": {"en": "Shop", "ur": "دکان", "ar": "متجر", "zh": "商店"},
        "task": {"en": "Build a small shop inventory and daily sales tracker",
                 "ur": "دکان کے اسٹاک اور روزانہ فروخت کا نظام بنائیں",
                 "ar": "ابنِ نظام مخزون ومبيعات يومية لمتجر صغير",
                 "zh": "做一个小商店库存和每日销售跟踪工具"}},
    "school": {
        "label": {"en": "School", "ur": "اسکول", "ar": "مدرسة", "zh": "学校"},
        "task": {"en": "Build a school attendance and fee reminder tool",
                 "ur": "اسکول حاضری اور فیس یاد دہانی بنائیں",
                 "ar": "ابنِ أداة حضور وتذكير برسوم المدرسة",
                 "zh": "做一个学校考勤和费用提醒工具"}},
    "freelancer": {
        "label": {"en": "Freelancer", "ur": "فری لانسر", "ar": "مستقل", "zh": "自由职业者"},
        "task": {"en": "Build a freelancer invoice and client follow-up tool",
                 "ur": "فری لانسر انوائس اور کلائنٹ فالو اپ بنائیں",
                 "ar": "ابنِ أداة فواتير ومتابعة عملاء للمستقل",
                 "zh": "做一个自由职业者发票和客户跟进工具"}},
    "pharmacy": {
        "label": {"en": "Pharmacy", "ur": "فارمیسی", "ar": "صيدلية", "zh": "药房"},
        "task": {"en": "Build a pharmacy refill reminder tool",
                 "ur": "فارمیسی دوائی یاد دہانی بنائیں",
                 "ar": "ابنِ أداة تذكير بإعادة صرف الدواء",
                 "zh": "做一个药房续药提醒工具"}},
}

# Routine cards: label + description per language (task preset stays English
# internally so the planner sees a stable instruction).
ROUTINE_STRINGS = {
    "morning-report": {
        "label": {"en": "Morning report", "ur": "صبح کی رپورٹ",
                  "ar": "تقرير الصباح", "zh": "晨间报告"},
        "desc": {"en": "Yesterday done, today priorities, blockers",
                 "ur": "کل کا کام، آج کی ترجیحات، رکاوٹیں",
                 "ar": "عمل الأمس، أولويات اليوم، العوائق",
                 "zh": "昨日完成、今日优先、阻塞事项"}},
    "job-hunt": {
        "label": {"en": "Daily job hunt", "ur": "روزانہ نوکری تلاش",
                  "ar": "البحث اليومي عن عمل", "zh": "每日求职"},
        "desc": {"en": "Screen, shortlist, dedup, approval-ready",
                 "ur": "چھان بین، مختصر فہرست، منظوری کے لیے تیار",
                 "ar": "فرز، قائمة مختصرة، جاهز للموافقة",
                 "zh": "筛选、入围、去重、待批准"}},
    "content-pipeline": {
        "label": {"en": "Content pipeline", "ur": "مواد پائپ لائن",
                  "ar": "خط المحتوى", "zh": "内容流水线"},
        "desc": {"en": "Clean blocks, exact order, approval first",
                 "ur": "صاف بلاک، درست ترتیب، پہلے منظوری",
                 "ar": "كتل نظيفة، ترتيب دقيق، الموافقة أولًا",
                 "zh": "整洁分块、准确顺序、先批准"}},
    "freelance-ops": {
        "label": {"en": "Freelance ops check", "ur": "فری لانس جانچ",
                  "ar": "فحص العمل الحر", "zh": "自由职业检查"},
        "desc": {"en": "Inbox, invitations, orders, draft replies",
                 "ur": "ان باکس، دعوتیں، آرڈر، جواب کا مسودہ",
                 "ar": "البريد، الدعوات، الطلبات، مسودات الرد",
                 "zh": "收件箱、邀请、订单、回复草稿"}},
}


def translate(en, lang, ur=None):
    """One string in one language. Falls back to English, never mixes."""
    if lang == "en":
        return en
    entry = STRINGS.get(en, {})
    if lang == "ur" and ur:
        return ur
    return entry.get(lang, en)


def all_variants(en, ur=None):
    """{en, ur, ar, zh} for one source string."""
    return {lang: translate(en, lang, ur) for lang in LANGUAGES}
