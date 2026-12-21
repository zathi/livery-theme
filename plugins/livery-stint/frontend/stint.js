/* livery stint: after two hours of one game without a break, one quiet
   system notification, "2 h straight: stretch?". once per session: a game
   that stops and starts again is a new stint. it runs in Steam's shared
   context, reads what Steam says is running, and only asks the backend to
   show the notification. nothing is stored */
const STINT = 2 * 60 * 60 * 1000;
const CHECK = 15 * 1000;
const WORDS = {
    en: "2 h straight: stretch?",
    pt: "2 h seguidas: alongar?",
};

const language = () => {
    try {
        const locale = String(window.LocalizationManager?.m_rgLocalesToUse?.[0] || "en");
        return /^pt/i.test(locale) ? "pt" : "en";
    } catch (e) { return "en"; }
};

const running = () => {
    try { return (window.SteamUIStore?.RunningApps || []).map((a) => String(a.appid ?? a.unAppID)); }
    catch (e) { return []; }
};

const stints = new Map(); // appid -> { since, told }

function check() {
    const ids = running();
    for (const id of ids) if (!stints.has(id)) stints.set(id, { since: Date.now(), told: false });
    for (const id of [...stints.keys()]) if (!ids.includes(id)) stints.delete(id);
    for (const stint of stints.values()) {
        if (stint.told || Date.now() - stint.since < STINT) continue;
        stint.told = true;
        // one argument: Millennium hands a backend its arguments by position
        Millennium.callServerMethod(pluginName, "Notify", { text: WORDS[language()] }).catch(() => { /* the system had no way to show it */ });
    }
}

export default async function main() {
    setInterval(check, CHECK);
    check();
}
