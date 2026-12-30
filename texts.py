"""Все фразы бота. Чтобы добавить язык, скопируйте любой словарь, переведите и впишите его в LANGS."""

RU = {
    "b_receive": "📥 Получить MFC", "b_report": "📊 Отчёт", "b_group": "👥 Добавить бота в группу",
    "b_7": "За 7 дней", "b_30": "За 30 дней",
    "receive": "📥 <b>Перевод MFC на этот адрес</b>\n\n<code>{address}</code>\n\nСеть: MFCoin 2.0 (Main Net). Перед отправкой сверьте последние символы: <b>{tail}</b>",
    "report_pick": "📊 <b>Отчёт по кошельку «{label}»</b>\n\nЗа какой срок посчитать?",
    "report_wait": "⏳ <b>Считаю…</b>\n\nЕсли операций много, это займёт до минуты.",
    "report": "📊 <b>Отчёт за {days} дн.</b> · {label}\n\n<blockquote>📥 Пришло: <b>{came} MFC</b> ({came_n})\n📤 Ушло: <b>{went} MFC</b> ({went_n})\n⛏ Награды: <b>{rewards} MFC</b> ({rewards_n})\n🧾 Комиссии: <b>{fees} MFC</b></blockquote>\n\nИтог: <b>{total} MFC</b>",
    "report_cut": "⚠️ Операций слишком много, посчитал только с {since} UTC.",
    "s_min": "🔔 Поступления: {value}", "s_net": "🚨 Сбои сети: {state}", "s_big": "🐋 Крупные переводы: {value}",
    "any": "все", "from_amount": "от {amount} MFC",
    "min": "🔔 <b>О каких поступлениях писать?</b>\n\nВыберите наименьшую сумму. Мелкие переводы будут приходить без уведомления.\n\n<blockquote>Об отправках и токенах пишу всегда. Так вы сразу заметите чужой перевод с вашего кошелька.</blockquote>",
    "g_hello": "👋 <b>Всем привет! Это MFC Watch</b>\n\nБуду писать сюда о событиях в сети MFCoin 2.0:\n\n<blockquote>🐋 крупные переводы от {amount} MFC\n🆕 новые токены\n🚨 сбои сети</blockquote>\n\nСообщения в чате я не читаю. Настроить меня могут администраторы.",
    "g_settings": "⚙️ <b>Настройки группы</b>\n\n<blockquote>🐋 <b>Крупные переводы</b> – от какой суммы MFC писать\n🆕 <b>Новые токены</b> – о каждом новом токене в сети\n🚨 <b>Сбои сети</b> – если переводы перестали подтверждаться</blockquote>\n\nМенять могут только администраторы.",
    "g_big": "🐋 <b>Какие переводы считать крупными?</b>\n\nБот напишет о переводах от выбранной суммы.",
    "g_admins": "Настройки меняют только администраторы группы.",
    "big": "🐋 <b>{amount} MFC</b>\nКрупный перевод\n\n<blockquote>От кого\n<code>{sender}</code>\n\nКому\n<code>{receiver}</code></blockquote>\n\n<i>{time} UTC</i>",
    "alarm_lag": "🚨 <b>Сеть MFCoin подтверждает переводы с задержкой</b>\n\nПодтверждение отстаёт на {n} блоков. Новые переводы могут идти дольше обычного. Напишу, когда всё наладится.",
    "alarm_late": "🚨 <b>Данные сети MFCoin не обновляются</b>\n\nПоследнее обновление было {n} мин. назад. Уведомления могут задержаться. Напишу, когда всё наладится.",
    "alarm_over": "🟢 <b>Сеть MFCoin снова работает нормально</b>",
    "c_network": "Состояние сети",
    "name": "Русский", "flag": "🇷🇺",
    "hello": "👋 <b>Привет! Это MFC Watch</b>\n\nСлежу за кошельками MFCoin 2.0 и пишу, когда приходят или уходят монеты.\n\n"
             "<blockquote>1️⃣ Вы присылаете адрес кошелька\n2️⃣ Я слежу за ним\n3️⃣ Случился перевод – вы получаете сообщение</blockquote>\n\n"
             "🔒 Нужен только адрес. Сид-фразу и приватный ключ не присылайте никому, мне тоже.",
    "home": "👁 <b>MFC Watch</b>\nУведомления о кошельках MFCoin 2.0\n\n"
            "<blockquote>👛 Кошельков: <b>{count}</b> из {limit}\n⛏ Награды за майнинг: <b>{rewards}</b>\n🆕 Новые токены: <b>{tokens}</b></blockquote>",
    "home_empty": "👁 <b>MFC Watch</b>\nУведомления о кошельках MFCoin 2.0\n\nВы пока ни за чем не следите. Добавьте первый кошелёк, это займёт полминуты 👇",
    "on": "вкл", "off": "выкл",
    "b_add": "➕ Добавить кошелёк", "b_list": "👛 Мои кошельки", "b_net": "🌐 Сеть", "b_set": "⚙️ Настройки",
    "b_help": "❓ Помощь", "b_home": "🏠 Меню", "b_back": "← Назад", "b_cancel": "Отмена",
    "b_refresh": "🔄 Обновить", "b_rename": "✏️ Название", "b_copy": "📋 Копировать адрес",
    "b_explorer": "🔎 В эксплорере", "b_remove": "🗑 Не следить", "b_remove_yes": "Да, не следить",
    "b_wallet": "👛 Открыть кошелёк", "b_wipe": "🗑 Удалить мои данные", "b_wipe_yes": "Да, удалить всё",
    "add": "➕ <b>Новый кошелёк</b>\n\nПришлите его адрес сообщением. Он начинается с <code>mfcx1</code>.\n\n"
           "<blockquote><b>Где взять адрес</b>\nОткройте MFCoin Wallet, выберите Receive MFC и скопируйте адрес.</blockquote>",
    "added": "✅ <b>Готово, слежу за этим кошельком</b>",
    "bad_address": "❌ <b>Адрес не подходит</b>\n\nВ нём опечатка или не хватает символов. Скопируйте его из кошелька ещё раз и пришлите сюда.",
    "testnet": "🧪 <b>Это адрес тестовой сети</b>\n\nЯ слежу за основной сетью. Там адреса начинаются с <code>mfcx1</code>, без буквы t.",
    "limit": "✋ <b>Уже {n} кошельков, это максимум</b>\n\nУберите лишний, и можно будет добавить новый.",
    "duplicate": "👌 <b>За этим кошельком я уже слежу</b>",
    "unavailable": "😴 <b>Сервер MFCoin сейчас не отвечает</b>\n\nПопробуйте через пару минут. Уведомления не потеряются: я пришлю их, когда связь вернётся.",
    "wallet_n": "Кошелёк {n}",
    "list": "👛 <b>Мои кошельки</b>\n\n💰 Всего: <b>{total} MFC</b>\n\nНажмите на кошелёк, чтобы открыть его.",
    "list_plain": "👛 <b>Мои кошельки</b>\n\nБалансы сейчас недоступны, но кошельки на месте.",
    "reserved": "🔒 В резерве: {amount} MFC", "tokens": "🪙 <b>Токены</b>", "recent": "🕓 <b>Последние операции</b>",
    "updated": "Обновлено {time} UTC",
    "rename": "✏️ <b>Новое название</b>\n\nКак назвать «{label}»? Пришлите название сообщением, до {n} символов.",
    "remove": "🗑 <b>Перестать следить за «{label}»?</b>\n\nУведомлений о нём больше не будет. С самим кошельком и деньгами ничего не случится.",
    "removed": "Больше не слежу за «{label}».",
    "in": "Поступление", "out": "Отправка", "between": "Между вашими кошельками", "mint": "Выпуск токенов", "burn": "Сжигание токенов",
    "from": "От кого", "to": "Кому",
    "fake": "⚠️ Это токен с похожим названием, а не монета MFC.",
    "rewards": "⛏ <b>+{amount} MFC</b>\nНаграды за час · {label}\n\n<blockquote>Начислений: {count}</blockquote>",
    "new_token": "🆕 <b>Новый токен в сети</b>\n\n<blockquote>Название: <code>{name}</code>\nТикер: <code>{symbol}</code>\nВыпущено: {supply}\nНомер: #{id}</blockquote>\n\n<i>Выпустить токен может любой. Это не совет покупать.</i>",
    "no_name": "без названия",
    "settings": "⚙️ <b>Настройки</b>\n\n<blockquote>🔔 <b>Поступления</b> – от какой суммы MFC писать\n⛏ <b>Награды за майнинг</b> – сколько пришло, раз в час\n🆕 <b>Новые токены</b> – о каждом новом токене в сети\n🚨 <b>Сбои сети</b> – если переводы перестали подтверждаться</blockquote>\n\nНажмите на кнопку, чтобы изменить.",
    "s_rewards": "⛏ Награды за майнинг: {state}", "s_tokens": "🆕 Новые токены: {state}", "s_lang": "🌍 Язык: {name}",
    "lang": "🌍 <b>Выберите язык</b>",
    "net": "🌐 <b>Сеть MFCoin 2.0</b>\n\n{verdict}\n\n<blockquote>Последний блок: <b>{best}</b>\nПодтверждён: <b>{finalized}</b>\nУзлов на связи: <b>{peers}</b></blockquote>",
    "net_ok": "🟢 <b>Всё работает</b>", "net_late": "🟡 <b>Данные отстают на {n} мин.</b> Уведомления могут задержаться.",
    "net_lag": "🟡 <b>Подтверждение отстаёт на {n} блоков.</b> Уведомления придут после него.",
    "help": "❓ <b>Частые вопросы</b>\n\n"
            "<b>Может ли бот забрать мои деньги?</b>\n<blockquote>Нет. Он знает только адрес и читает открытые данные сети. Отправлять монеты он не умеет.</blockquote>\n\n"
            "<b>Как добавить кошелёк?</b>\n<blockquote>Просто пришлите адрес <code>mfcx1…</code>. После него можно сразу написать название.</blockquote>\n\n"
            "<b>Когда приходит уведомление?</b>\n<blockquote>После того как сеть подтвердит перевод. Обычно это меньше минуты.</blockquote>\n\n"
            "<b>Что такое ⛏ награды?</b>\n<blockquote>Сеть выдаёт новые монеты тем, кто майнит или подтверждает блоки. Если вы этого не делаете, наград не будет, и сводка вам не нужна.</blockquote>\n\n"
            "<b>Что такое 🪙 токены?</b>\n<blockquote>Кроме монеты MFC, в сети есть токены. Их выпускают сами участники, поэтому название ничего не гарантирует. Сверяйте номер токена.</blockquote>\n\n"
            "<b>Чей это бот?</b>\n<blockquote>Его сделал участник сообщества. Это не официальный бот MFCoin.</blockquote>",
    "secret": "🚨 <b>Похоже, это сид-фраза или приватный ключ</b>\n\nЯ его не сохранил. Проверьте, что сообщение исчезло из чата. Если ключ от настоящего кошелька, создайте новый кошелёк и переведите деньги туда.",
    "wipe": "🗑 <b>Удалить все ваши данные?</b>\n\nЯ забуду ваши кошельки и настройки. Уведомлений больше не будет.",
    "wiped": "✅ Готово, ваших данных у меня больше нет.\n\nВернуться можно командой /start.",
    "unknown": "🤔 <b>Не понял сообщение</b>\n\nПришлите адрес кошелька <code>mfcx1…</code> или откройте меню.",
    "c_menu": "Главное меню", "c_add": "Добавить кошелёк", "c_list": "Мои кошельки", "c_settings": "Настройки и язык", "c_help": "Частые вопросы",
    "about": "Слежу за кошельками MFCoin 2.0 и пишу, когда приходят или уходят монеты и токены.\n\n🔒 Нужен только адрес, ключи не нужны.\n\nНеофициальный бот сообщества.",
    "about_short": "Уведомления о переводах MFCoin 2.0. Неофициальный бот сообщества.",
}

EN = {
    "b_receive": "📥 Receive MFC", "b_report": "📊 Report", "b_group": "👥 Add the bot to a group",
    "b_7": "Last 7 days", "b_30": "Last 30 days",
    "receive": "📥 <b>Send MFC to this address</b>\n\n<code>{address}</code>\n\nNetwork: MFCoin 2.0 (Main Net). Before sending, check the last characters: <b>{tail}</b>",
    "report_pick": "📊 <b>Report for “{label}”</b>\n\nWhich period?",
    "report_wait": "⏳ <b>Counting…</b>\n\nWith many operations this can take up to a minute.",
    "report": "📊 <b>Last {days} days</b> · {label}\n\n<blockquote>📥 Received: <b>{came} MFC</b> ({came_n})\n📤 Sent: <b>{went} MFC</b> ({went_n})\n⛏ Rewards: <b>{rewards} MFC</b> ({rewards_n})\n🧾 Fees: <b>{fees} MFC</b></blockquote>\n\nTotal: <b>{total} MFC</b>",
    "report_cut": "⚠️ There are too many operations, so I counted only from {since} UTC.",
    "s_min": "🔔 Incoming: {value}", "s_net": "🚨 Network issues: {state}", "s_big": "🐋 Large transfers: {value}",
    "any": "all", "from_amount": "from {amount} MFC",
    "min": "🔔 <b>Which incoming transfers should I report?</b>\n\nChoose the smallest amount. Smaller transfers will arrive without an alert.\n\n<blockquote>I always report outgoing transfers and tokens. This way you notice at once if someone else moves your money.</blockquote>",
    "g_hello": "👋 <b>Hi everyone! This is MFC Watch</b>\n\nI will post MFCoin 2.0 network events here:\n\n<blockquote>🐋 large transfers from {amount} MFC\n🆕 new tokens\n🚨 network issues</blockquote>\n\nI do not read your chat messages. Administrators can change my settings.",
    "g_settings": "⚙️ <b>Group settings</b>\n\n<blockquote>🐋 <b>Large transfers</b> – the smallest MFC amount to post\n🆕 <b>New tokens</b> – every new token on the network\n🚨 <b>Network issues</b> – when transfers stop being confirmed</blockquote>\n\nOnly administrators can change them.",
    "g_big": "🐋 <b>Which transfers are large?</b>\n\nThe bot will post transfers from the chosen amount.",
    "g_admins": "Only group administrators can change the settings.",
    "big": "🐋 <b>{amount} MFC</b>\nLarge transfer\n\n<blockquote>From\n<code>{sender}</code>\n\nTo\n<code>{receiver}</code></blockquote>\n\n<i>{time} UTC</i>",
    "alarm_lag": "🚨 <b>MFCoin confirms transfers with a delay</b>\n\nFinality is {n} blocks behind. New transfers may take longer than usual. I will write when it is back to normal.",
    "alarm_late": "🚨 <b>MFCoin network data is not updating</b>\n\nThe last update was {n} min ago. Alerts may be late. I will write when it is back to normal.",
    "alarm_over": "🟢 <b>The MFCoin network is back to normal</b>",
    "c_network": "Network status",
    "name": "English", "flag": "🇬🇧",
    "hello": "👋 <b>Hi! This is MFC Watch</b>\n\nI watch MFCoin 2.0 wallets and message you when coins arrive or leave.\n\n"
             "<blockquote>1️⃣ You send a wallet address\n2️⃣ I watch it\n3️⃣ A transfer happens and you get a message</blockquote>\n\n"
             "🔒 I only need the address. Never send your seed phrase or private key to anyone, including me.",
    "home": "👁 <b>MFC Watch</b>\nMFCoin 2.0 wallet alerts\n\n"
            "<blockquote>👛 Wallets: <b>{count}</b> of {limit}\n⛏ Mining rewards: <b>{rewards}</b>\n🆕 New tokens: <b>{tokens}</b></blockquote>",
    "home_empty": "👁 <b>MFC Watch</b>\nMFCoin 2.0 wallet alerts\n\nYou are not watching anything yet. Add your first wallet, it takes half a minute 👇",
    "on": "on", "off": "off",
    "b_add": "➕ Add a wallet", "b_list": "👛 My wallets", "b_net": "🌐 Network", "b_set": "⚙️ Settings",
    "b_help": "❓ Help", "b_home": "🏠 Menu", "b_back": "← Back", "b_cancel": "Cancel",
    "b_refresh": "🔄 Refresh", "b_rename": "✏️ Rename", "b_copy": "📋 Copy address",
    "b_explorer": "🔎 Explorer", "b_remove": "🗑 Stop watching", "b_remove_yes": "Yes, stop watching",
    "b_wallet": "👛 Open wallet", "b_wipe": "🗑 Delete my data", "b_wipe_yes": "Yes, delete everything",
    "add": "➕ <b>New wallet</b>\n\nSend its address as a message. It starts with <code>mfcx1</code>.\n\n"
           "<blockquote><b>Where to find it</b>\nOpen MFCoin Wallet, choose Receive MFC and copy the address.</blockquote>",
    "added": "✅ <b>Done, I am watching this wallet</b>",
    "bad_address": "❌ <b>This address is not valid</b>\n\nIt has a typo or missing characters. Copy it from the wallet again and send it here.",
    "testnet": "🧪 <b>This is a testnet address</b>\n\nI watch Main Net, where addresses start with <code>mfcx1</code>, without the letter t.",
    "limit": "✋ <b>You already have {n} wallets, the maximum</b>\n\nRemove one to add another.",
    "duplicate": "👌 <b>I already watch this wallet</b>",
    "unavailable": "😴 <b>The MFCoin server is not responding</b>\n\nTry again in a couple of minutes. No alerts will be lost: I will send them once the connection is back.",
    "wallet_n": "Wallet {n}",
    "list": "👛 <b>My wallets</b>\n\n💰 Total: <b>{total} MFC</b>\n\nTap a wallet to open it.",
    "list_plain": "👛 <b>My wallets</b>\n\nBalances are unavailable right now, but your wallets are safe here.",
    "reserved": "🔒 Reserved: {amount} MFC", "tokens": "🪙 <b>Tokens</b>", "recent": "🕓 <b>Recent activity</b>",
    "updated": "Updated {time} UTC",
    "rename": "✏️ <b>New name</b>\n\nWhat should “{label}” be called? Send the name as a message, up to {n} characters.",
    "remove": "🗑 <b>Stop watching “{label}”?</b>\n\nYou will get no more alerts about it. The wallet and its money are not affected.",
    "removed": "I no longer watch “{label}”.",
    "in": "Received", "out": "Sent", "between": "Between your wallets", "mint": "Tokens minted", "burn": "Tokens burned",
    "from": "From", "to": "To",
    "fake": "⚠️ This is a token with a similar name, not the MFC coin.",
    "rewards": "⛏ <b>+{amount} MFC</b>\nRewards in the last hour · {label}\n\n<blockquote>Payouts: {count}</blockquote>",
    "new_token": "🆕 <b>New token on the network</b>\n\n<blockquote>Name: <code>{name}</code>\nTicker: <code>{symbol}</code>\nSupply: {supply}\nNumber: #{id}</blockquote>\n\n<i>Anyone can issue a token. This is not advice to buy.</i>",
    "no_name": "no name",
    "settings": "⚙️ <b>Settings</b>\n\n<blockquote>🔔 <b>Incoming</b> – the smallest MFC amount to report\n⛏ <b>Mining rewards</b> – how much arrived, once an hour\n🆕 <b>New tokens</b> – every new token on the network\n🚨 <b>Network issues</b> – when transfers stop being confirmed</blockquote>\n\nTap a button to change it.",
    "s_rewards": "⛏ Mining rewards: {state}", "s_tokens": "🆕 New tokens: {state}", "s_lang": "🌍 Language: {name}",
    "lang": "🌍 <b>Choose a language</b>",
    "net": "🌐 <b>MFCoin 2.0 network</b>\n\n{verdict}\n\n<blockquote>Latest block: <b>{best}</b>\nFinalized: <b>{finalized}</b>\nConnected nodes: <b>{peers}</b></blockquote>",
    "net_ok": "🟢 <b>Everything works</b>", "net_late": "🟡 <b>The data is {n} min behind.</b> Alerts may be late.",
    "net_lag": "🟡 <b>Finality is {n} blocks behind.</b> Alerts arrive after it.",
    "help": "❓ <b>Common questions</b>\n\n"
            "<b>Can the bot take my money?</b>\n<blockquote>No. It only knows the address and reads public network data. It cannot send coins.</blockquote>\n\n"
            "<b>How do I add a wallet?</b>\n<blockquote>Just send an <code>mfcx1…</code> address. You can write a name right after it.</blockquote>\n\n"
            "<b>When do alerts arrive?</b>\n<blockquote>After the network finalizes the transfer. Usually in less than a minute.</blockquote>\n\n"
            "<b>What are ⛏ rewards?</b>\n<blockquote>The network gives new coins to those who mine or finalize blocks. If you do not do this, there are no rewards and you do not need the summary.</blockquote>\n\n"
            "<b>What are 🪙 tokens?</b>\n<blockquote>Besides the MFC coin, the network has tokens. Members issue them, so a name guarantees nothing. Check the token number.</blockquote>\n\n"
            "<b>Whose bot is this?</b>\n<blockquote>It was made by a community member. It is not an official MFCoin bot.</blockquote>",
    "secret": "🚨 <b>This looks like a seed phrase or private key</b>\n\nI did not save it. Check that the message is gone from this chat. If it belongs to a real wallet, create a new wallet and move the funds there.",
    "wipe": "🗑 <b>Delete all your data?</b>\n\nI will forget your wallets and settings. You will get no more alerts.",
    "wiped": "✅ Done, I no longer have your data.\n\nUse /start to come back.",
    "unknown": "🤔 <b>I did not get that</b>\n\nSend an <code>mfcx1…</code> wallet address or open the menu.",
    "c_menu": "Main menu", "c_add": "Add a wallet", "c_list": "My wallets", "c_settings": "Settings and language", "c_help": "Common questions",
    "about": "I watch MFCoin 2.0 wallets and message you when coins or tokens arrive or leave.\n\n🔒 I only need the address, never your keys.\n\nUnofficial community bot.",
    "about_short": "MFCoin 2.0 transfer alerts. Unofficial community bot.",
}

ES = {
    "b_receive": "📥 Recibir MFC", "b_report": "📊 Informe", "b_group": "👥 Añadir el bot a un grupo",
    "b_7": "Últimos 7 días", "b_30": "Últimos 30 días",
    "receive": "📥 <b>Envía MFC a esta dirección</b>\n\n<code>{address}</code>\n\nRed: MFCoin 2.0 (Main Net). Antes de enviar, comprueba los últimos caracteres: <b>{tail}</b>",
    "report_pick": "📊 <b>Informe de «{label}»</b>\n\n¿Qué periodo quieres ver?",
    "report_wait": "⏳ <b>Calculando…</b>\n\nSi hay muchas operaciones, puede tardar hasta un minuto.",
    "report": "📊 <b>Últimos {days} días</b> · {label}\n\n<blockquote>📥 Recibido: <b>{came} MFC</b> ({came_n})\n📤 Enviado: <b>{went} MFC</b> ({went_n})\n⛏ Recompensas: <b>{rewards} MFC</b> ({rewards_n})\n🧾 Comisiones: <b>{fees} MFC</b></blockquote>\n\nTotal: <b>{total} MFC</b>",
    "report_cut": "⚠️ Hay demasiadas operaciones, así que solo he contado desde {since} UTC.",
    "s_min": "🔔 Entradas: {value}", "s_net": "🚨 Fallos de red: {state}", "s_big": "🐋 Grandes transferencias: {value}",
    "any": "todas", "from_amount": "desde {amount} MFC",
    "min": "🔔 <b>¿De qué entradas te aviso?</b>\n\nElige la cantidad mínima. Las transferencias menores llegarán sin aviso.\n\n<blockquote>Siempre aviso de los envíos y de los tokens. Así notarás enseguida si otra persona mueve tu dinero.</blockquote>",
    "g_hello": "👋 <b>¡Hola a todos! Soy MFC Watch</b>\n\nPublicaré aquí lo que pasa en la red MFCoin 2.0:\n\n<blockquote>🐋 grandes transferencias desde {amount} MFC\n🆕 tokens nuevos\n🚨 fallos de red</blockquote>\n\nNo leo los mensajes del chat. Los administradores pueden cambiar mis ajustes.",
    "g_settings": "⚙️ <b>Ajustes del grupo</b>\n\n<blockquote>🐋 <b>Grandes transferencias</b> – desde qué cantidad de MFC publicar\n🆕 <b>Tokens nuevos</b> – cada token nuevo en la red\n🚨 <b>Fallos de red</b> – si las transferencias dejan de confirmarse</blockquote>\n\nSolo los administradores pueden cambiarlos.",
    "g_big": "🐋 <b>¿Qué transferencias son grandes?</b>\n\nEl bot publicará las transferencias desde la cantidad elegida.",
    "g_admins": "Solo los administradores del grupo pueden cambiar los ajustes.",
    "big": "🐋 <b>{amount} MFC</b>\nGran transferencia\n\n<blockquote>De\n<code>{sender}</code>\n\nPara\n<code>{receiver}</code></blockquote>\n\n<i>{time} UTC</i>",
    "alarm_lag": "🚨 <b>MFCoin confirma las transferencias con retraso</b>\n\nLa confirmación va {n} bloques por detrás. Las transferencias nuevas pueden tardar más. Avisaré cuando todo vuelva a la normalidad.",
    "alarm_late": "🚨 <b>Los datos de la red MFCoin no se actualizan</b>\n\nLa última actualización fue hace {n} min. Los avisos pueden tardar. Avisaré cuando todo vuelva a la normalidad.",
    "alarm_over": "🟢 <b>La red MFCoin vuelve a funcionar con normalidad</b>",
    "c_network": "Estado de la red",
    "name": "Español", "flag": "🇪🇸",
    "hello": "👋 <b>¡Hola! Soy MFC Watch</b>\n\nVigilo billeteras de MFCoin 2.0 y te aviso cuando entran o salen monedas.\n\n"
             "<blockquote>1️⃣ Me envías la dirección de una billetera\n2️⃣ Yo la vigilo\n3️⃣ Hay una transferencia y recibes un mensaje</blockquote>\n\n"
             "🔒 Solo necesito la dirección. No envíes tu frase semilla ni tu clave privada a nadie, tampoco a mí.",
    "home": "👁 <b>MFC Watch</b>\nAvisos de billeteras MFCoin 2.0\n\n"
            "<blockquote>👛 Billeteras: <b>{count}</b> de {limit}\n⛏ Recompensas de minería: <b>{rewards}</b>\n🆕 Tokens nuevos: <b>{tokens}</b></blockquote>",
    "home_empty": "👁 <b>MFC Watch</b>\nAvisos de billeteras MFCoin 2.0\n\nTodavía no vigilas nada. Añade tu primera billetera, tardas medio minuto 👇",
    "on": "sí", "off": "no",
    "b_add": "➕ Añadir billetera", "b_list": "👛 Mis billeteras", "b_net": "🌐 Red", "b_set": "⚙️ Ajustes",
    "b_help": "❓ Ayuda", "b_home": "🏠 Menú", "b_back": "← Atrás", "b_cancel": "Cancelar",
    "b_refresh": "🔄 Actualizar", "b_rename": "✏️ Nombre", "b_copy": "📋 Copiar dirección",
    "b_explorer": "🔎 Explorador", "b_remove": "🗑 Dejar de vigilar", "b_remove_yes": "Sí, dejar de vigilar",
    "b_wallet": "👛 Abrir billetera", "b_wipe": "🗑 Borrar mis datos", "b_wipe_yes": "Sí, borrar todo",
    "add": "➕ <b>Nueva billetera</b>\n\nEnvía su dirección en un mensaje. Empieza por <code>mfcx1</code>.\n\n"
           "<blockquote><b>Dónde encontrarla</b>\nAbre MFCoin Wallet, elige Receive MFC y copia la dirección.</blockquote>",
    "added": "✅ <b>Listo, ya vigilo esta billetera</b>",
    "bad_address": "❌ <b>La dirección no es válida</b>\n\nTiene un error o le faltan caracteres. Cópiala de nuevo desde la billetera y envíala aquí.",
    "testnet": "🧪 <b>Es una dirección de la red de pruebas</b>\n\nYo vigilo la red principal, donde las direcciones empiezan por <code>mfcx1</code>, sin la letra t.",
    "limit": "✋ <b>Ya tienes {n} billeteras, es el máximo</b>\n\nQuita una para añadir otra.",
    "duplicate": "👌 <b>Ya vigilo esta billetera</b>",
    "unavailable": "😴 <b>El servidor de MFCoin no responde</b>\n\nInténtalo en un par de minutos. No se perderá ningún aviso: los enviaré cuando vuelva la conexión.",
    "wallet_n": "Billetera {n}",
    "list": "👛 <b>Mis billeteras</b>\n\n💰 Total: <b>{total} MFC</b>\n\nToca una billetera para abrirla.",
    "list_plain": "👛 <b>Mis billeteras</b>\n\nLos saldos no están disponibles ahora, pero tus billeteras siguen aquí.",
    "reserved": "🔒 En reserva: {amount} MFC", "tokens": "🪙 <b>Tokens</b>", "recent": "🕓 <b>Últimas operaciones</b>",
    "updated": "Actualizado {time} UTC",
    "rename": "✏️ <b>Nuevo nombre</b>\n\n¿Cómo se llamará «{label}»? Envía el nombre en un mensaje, hasta {n} caracteres.",
    "remove": "🗑 <b>¿Dejar de vigilar «{label}»?</b>\n\nNo recibirás más avisos sobre ella. La billetera y su dinero no cambian.",
    "removed": "Ya no vigilo «{label}».",
    "in": "Recibido", "out": "Enviado", "between": "Entre tus billeteras", "mint": "Tokens emitidos", "burn": "Tokens quemados",
    "from": "De", "to": "Para",
    "fake": "⚠️ Es un token con un nombre parecido, no la moneda MFC.",
    "rewards": "⛏ <b>+{amount} MFC</b>\nRecompensas de la última hora · {label}\n\n<blockquote>Pagos: {count}</blockquote>",
    "new_token": "🆕 <b>Nuevo token en la red</b>\n\n<blockquote>Nombre: <code>{name}</code>\nSímbolo: <code>{symbol}</code>\nEmitidos: {supply}\nNúmero: #{id}</blockquote>\n\n<i>Cualquiera puede emitir un token. Esto no es un consejo de compra.</i>",
    "no_name": "sin nombre",
    "settings": "⚙️ <b>Ajustes</b>\n\n<blockquote>🔔 <b>Entradas</b> – desde qué cantidad de MFC avisar\n⛏ <b>Recompensas de minería</b> – cuánto ha llegado, cada hora\n🆕 <b>Tokens nuevos</b> – cada token nuevo en la red\n🚨 <b>Fallos de red</b> – si las transferencias dejan de confirmarse</blockquote>\n\nToca un botón para cambiarlo.",
    "s_rewards": "⛏ Recompensas de minería: {state}", "s_tokens": "🆕 Tokens nuevos: {state}", "s_lang": "🌍 Idioma: {name}",
    "lang": "🌍 <b>Elige un idioma</b>",
    "net": "🌐 <b>Red MFCoin 2.0</b>\n\n{verdict}\n\n<blockquote>Último bloque: <b>{best}</b>\nConfirmado: <b>{finalized}</b>\nNodos conectados: <b>{peers}</b></blockquote>",
    "net_ok": "🟢 <b>Todo funciona</b>", "net_late": "🟡 <b>Los datos llevan {n} min de retraso.</b> Los avisos pueden tardar.",
    "net_lag": "🟡 <b>La confirmación va {n} bloques por detrás.</b> Los avisos llegarán después.",
    "help": "❓ <b>Preguntas frecuentes</b>\n\n"
            "<b>¿Puede el bot quitarme el dinero?</b>\n<blockquote>No. Solo conoce la dirección y lee datos públicos de la red. No puede enviar monedas.</blockquote>\n\n"
            "<b>¿Cómo añado una billetera?</b>\n<blockquote>Envía una dirección <code>mfcx1…</code>. Después puedes escribir un nombre.</blockquote>\n\n"
            "<b>¿Cuándo llegan los avisos?</b>\n<blockquote>Cuando la red confirma la transferencia. Normalmente en menos de un minuto.</blockquote>\n\n"
            "<b>¿Qué son las ⛏ recompensas?</b>\n<blockquote>La red da monedas nuevas a quienes minan o confirman bloques. Si no lo haces, no habrá recompensas y no necesitas el resumen.</blockquote>\n\n"
            "<b>¿Qué son los 🪙 tokens?</b>\n<blockquote>Además de la moneda MFC, en la red hay tokens. Los emiten los propios usuarios, así que el nombre no garantiza nada. Comprueba el número del token.</blockquote>\n\n"
            "<b>¿De quién es este bot?</b>\n<blockquote>Lo hizo un miembro de la comunidad. No es un bot oficial de MFCoin.</blockquote>",
    "secret": "🚨 <b>Parece una frase semilla o una clave privada</b>\n\nNo la he guardado. Comprueba que el mensaje ya no está en el chat. Si es de una billetera real, crea una nueva y mueve allí tus fondos.",
    "wipe": "🗑 <b>¿Borrar todos tus datos?</b>\n\nOlvidaré tus billeteras y ajustes. No recibirás más avisos.",
    "wiped": "✅ Listo, ya no tengo tus datos.\n\nPuedes volver con /start.",
    "unknown": "🤔 <b>No te he entendido</b>\n\nEnvía una dirección <code>mfcx1…</code> o abre el menú.",
    "c_menu": "Menú principal", "c_add": "Añadir billetera", "c_list": "Mis billeteras", "c_settings": "Ajustes e idioma", "c_help": "Preguntas frecuentes",
    "about": "Vigilo billeteras de MFCoin 2.0 y te aviso cuando entran o salen monedas y tokens.\n\n🔒 Solo necesito la dirección, nunca tus claves.\n\nBot no oficial de la comunidad.",
    "about_short": "Avisos de transferencias MFCoin 2.0. Bot no oficial de la comunidad.",
}

ZH = {
    "b_receive": "📥 接收 MFC", "b_report": "📊 报告", "b_group": "👥 把机器人加入群组",
    "b_7": "最近 7 天", "b_30": "最近 30 天",
    "receive": "📥 <b>向此地址转入 MFC</b>\n\n<code>{address}</code>\n\n网络：MFCoin 2.0（Main Net）。转账前请核对最后几位：<b>{tail}</b>",
    "report_pick": "📊 <b>“{label}”的报告</b>\n\n统计哪段时间？",
    "report_wait": "⏳ <b>正在统计…</b>\n\n如果记录很多，最多需要一分钟。",
    "report": "📊 <b>最近 {days} 天</b> · {label}\n\n<blockquote>📥 转入：<b>{came} MFC</b>（{came_n}）\n📤 转出：<b>{went} MFC</b>（{went_n}）\n⛏ 奖励：<b>{rewards} MFC</b>（{rewards_n}）\n🧾 手续费：<b>{fees} MFC</b></blockquote>\n\n合计：<b>{total} MFC</b>",
    "report_cut": "⚠️ 记录太多，只统计了 {since} UTC 之后的部分。",
    "s_min": "🔔 转入：{value}", "s_net": "🚨 网络故障：{state}", "s_big": "🐋 大额转账：{value}",
    "any": "全部", "from_amount": "{amount} MFC 起",
    "min": "🔔 <b>转入多少才通知你？</b>\n\n请选择最低金额。更小的转入不会通知。\n\n<blockquote>转出和代币始终会通知。这样如果别人动了你的钱，你能马上发现。</blockquote>",
    "g_hello": "👋 <b>大家好！我是 MFC Watch</b>\n\n我会在这里发布 MFCoin 2.0 网络动态：\n\n<blockquote>🐋 {amount} MFC 起的大额转账\n🆕 新代币\n🚨 网络故障</blockquote>\n\n我不会读取聊天消息。管理员可以更改我的设置。",
    "g_settings": "⚙️ <b>群组设置</b>\n\n<blockquote>🐋 <b>大额转账</b> – 达到多少 MFC 才发布\n🆕 <b>新代币</b> – 网络上的每个新代币\n🚨 <b>网络故障</b> – 转账停止确认时</blockquote>\n\n只有管理员可以更改。",
    "g_big": "🐋 <b>多少算大额转账？</b>\n\n机器人会发布达到所选金额的转账。",
    "g_admins": "只有群组管理员可以更改设置。",
    "big": "🐋 <b>{amount} MFC</b>\n大额转账\n\n<blockquote>来自\n<code>{sender}</code>\n\n发往\n<code>{receiver}</code></blockquote>\n\n<i>{time} UTC</i>",
    "alarm_lag": "🚨 <b>MFCoin 转账确认出现延迟</b>\n\n确认落后 {n} 个区块。新转账可能比平时慢。恢复正常后我会通知。",
    "alarm_late": "🚨 <b>MFCoin 网络数据没有更新</b>\n\n上次更新是 {n} 分钟前。通知可能会晚到。恢复正常后我会通知。",
    "alarm_over": "🟢 <b>MFCoin 网络已恢复正常</b>",
    "c_network": "网络状态",
    "name": "中文", "flag": "🇨🇳",
    "hello": "👋 <b>你好！我是 MFC Watch</b>\n\n我关注 MFCoin 2.0 钱包，有币转入或转出时会通知你。\n\n"
             "<blockquote>1️⃣ 你发送钱包地址\n2️⃣ 我来关注它\n3️⃣ 发生转账时，你会收到消息</blockquote>\n\n"
             "🔒 我只需要地址。不要把助记词或私钥发给任何人，也不要发给我。",
    "home": "👁 <b>MFC Watch</b>\nMFCoin 2.0 钱包通知\n\n"
            "<blockquote>👛 钱包：<b>{count}</b> / {limit}\n⛏ 挖矿奖励：<b>{rewards}</b>\n🆕 新代币：<b>{tokens}</b></blockquote>",
    "home_empty": "👁 <b>MFC Watch</b>\nMFCoin 2.0 钱包通知\n\n你还没有关注任何钱包。添加第一个钱包，只需半分钟 👇",
    "on": "开", "off": "关",
    "b_add": "➕ 添加钱包", "b_list": "👛 我的钱包", "b_net": "🌐 网络", "b_set": "⚙️ 设置",
    "b_help": "❓ 帮助", "b_home": "🏠 菜单", "b_back": "← 返回", "b_cancel": "取消",
    "b_refresh": "🔄 刷新", "b_rename": "✏️ 改名", "b_copy": "📋 复制地址",
    "b_explorer": "🔎 区块浏览器", "b_remove": "🗑 取消关注", "b_remove_yes": "是，取消关注",
    "b_wallet": "👛 打开钱包", "b_wipe": "🗑 删除我的数据", "b_wipe_yes": "是，全部删除",
    "add": "➕ <b>新钱包</b>\n\n请把钱包地址发给我。地址以 <code>mfcx1</code> 开头。\n\n"
           "<blockquote><b>在哪里找到地址</b>\n打开 MFCoin Wallet，选择 Receive MFC，然后复制地址。</blockquote>",
    "added": "✅ <b>完成，已开始关注这个钱包</b>",
    "bad_address": "❌ <b>地址无效</b>\n\n地址有错误或缺少字符。请从钱包重新复制并发送。",
    "testnet": "🧪 <b>这是测试网地址</b>\n\n我只关注主网。主网地址以 <code>mfcx1</code> 开头，前面没有字母 t。",
    "limit": "✋ <b>已有 {n} 个钱包，达到上限</b>\n\n先移除一个，再添加新的。",
    "duplicate": "👌 <b>这个钱包已经在关注中</b>",
    "unavailable": "😴 <b>MFCoin 服务器暂时没有响应</b>\n\n请过几分钟再试。通知不会丢失，连接恢复后我会补发。",
    "wallet_n": "钱包 {n}",
    "list": "👛 <b>我的钱包</b>\n\n💰 总计：<b>{total} MFC</b>\n\n点击钱包查看详情。",
    "list_plain": "👛 <b>我的钱包</b>\n\n暂时无法获取余额，但你的钱包都还在。",
    "reserved": "🔒 已锁定：{amount} MFC", "tokens": "🪙 <b>代币</b>", "recent": "🕓 <b>最近记录</b>",
    "updated": "更新于 {time} UTC",
    "rename": "✏️ <b>新名称</b>\n\n给“{label}”起什么名字？请直接发送，最多 {n} 个字符。",
    "remove": "🗑 <b>取消关注“{label}”？</b>\n\n你将不再收到它的通知。钱包和里面的资金不受影响。",
    "removed": "已取消关注“{label}”。",
    "in": "转入", "out": "转出", "between": "你的钱包之间", "mint": "代币增发", "burn": "代币销毁",
    "from": "来自", "to": "发往",
    "fake": "⚠️ 这是名称相似的代币，不是 MFC 币。",
    "rewards": "⛏ <b>+{amount} MFC</b>\n过去一小时的奖励 · {label}\n\n<blockquote>发放次数：{count}</blockquote>",
    "new_token": "🆕 <b>网络上有新代币</b>\n\n<blockquote>名称：<code>{name}</code>\n代号：<code>{symbol}</code>\n发行量：{supply}\n编号：#{id}</blockquote>\n\n<i>任何人都可以发行代币。这不是购买建议。</i>",
    "no_name": "无名称",
    "settings": "⚙️ <b>设置</b>\n\n<blockquote>🔔 <b>转入</b> – 达到多少 MFC 才通知\n⛏ <b>挖矿奖励</b> – 每小时告诉你收到了多少\n🆕 <b>新代币</b> – 网络上的每个新代币\n🚨 <b>网络故障</b> – 转账停止确认时</blockquote>\n\n点击按钮即可更改。",
    "s_rewards": "⛏ 挖矿奖励：{state}", "s_tokens": "🆕 新代币：{state}", "s_lang": "🌍 语言：{name}",
    "lang": "🌍 <b>选择语言</b>",
    "net": "🌐 <b>MFCoin 2.0 网络</b>\n\n{verdict}\n\n<blockquote>最新区块：<b>{best}</b>\n已确认：<b>{finalized}</b>\n已连接节点：<b>{peers}</b></blockquote>",
    "net_ok": "🟢 <b>一切正常</b>", "net_late": "🟡 <b>数据延迟 {n} 分钟。</b>通知可能会晚到。",
    "net_lag": "🟡 <b>确认落后 {n} 个区块。</b>通知会在确认后发送。",
    "help": "❓ <b>常见问题</b>\n\n"
            "<b>机器人能拿走我的钱吗？</b>\n<blockquote>不能。它只知道地址，只读取网络上的公开数据，无法转账。</blockquote>\n\n"
            "<b>怎样添加钱包？</b>\n<blockquote>直接发送 <code>mfcx1…</code> 地址即可，后面还可以写上名称。</blockquote>\n\n"
            "<b>通知什么时候到？</b>\n<blockquote>网络确认转账之后，通常不到一分钟。</blockquote>\n\n"
            "<b>⛏ 奖励是什么？</b>\n<blockquote>网络会把新币发给挖矿或确认区块的人。如果你不参与，就没有奖励，也不需要这项汇总。</blockquote>\n\n"
            "<b>🪙 代币是什么？</b>\n<blockquote>除了 MFC 币，网络上还有代币。代币由用户自己发行，名称不能保证任何事情。请核对代币编号。</blockquote>\n\n"
            "<b>这是谁的机器人？</b>\n<blockquote>由社区成员制作，不是 MFCoin 官方机器人。</blockquote>",
    "secret": "🚨 <b>这看起来像助记词或私钥</b>\n\n我没有保存它。请确认这条消息已从聊天中消失。如果它属于真实钱包，请创建新钱包并把资金转过去。",
    "wipe": "🗑 <b>删除你的全部数据？</b>\n\n我会忘记你的钱包和设置，你将不再收到通知。",
    "wiped": "✅ 完成，我这里已没有你的数据。\n\n发送 /start 可以重新开始。",
    "unknown": "🤔 <b>我没看懂</b>\n\n请发送 <code>mfcx1…</code> 钱包地址，或打开菜单。",
    "c_menu": "主菜单", "c_add": "添加钱包", "c_list": "我的钱包", "c_settings": "设置和语言", "c_help": "常见问题",
    "about": "我关注 MFCoin 2.0 钱包，有币或代币转入、转出时通知你。\n\n🔒 只需要地址，绝不需要私钥。\n\n社区制作的非官方机器人。",
    "about_short": "MFCoin 2.0 转账通知。社区制作的非官方机器人。",
}

LANGS = {"ru": RU, "en": EN, "es": ES, "zh": ZH}


def t(lang, key, **values):
    return LANGS.get(lang, EN)[key].format(**values)


def guess_language(code):
    """Язык Telegram пользователя -> язык бота."""
    code = (code or "")[:2].lower()
    if code in ("uk", "be", "kk"):
        return "ru"
    return code if code in LANGS else "en"
