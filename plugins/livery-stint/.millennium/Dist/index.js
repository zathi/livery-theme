const MILLENNIUM_IS_CLIENT_MODULE=!0,pluginName="livery-stint";function InitializePlugins(){var e,t;let n;(e=window.PLUGIN_LIST||(window.PLUGIN_LIST={}))[pluginName]||(e[pluginName]={}),(t=window.MILLENNIUM_PLUGIN_SETTINGS_STORE||(window.MILLENNIUM_PLUGIN_SETTINGS_STORE={}))[pluginName]||(t[pluginName]={}),window.MILLENNIUM_SIDEBAR_NAVIGATION_PANELS||(window.MILLENNIUM_SIDEBAR_NAVIGATION_PANELS={}),function(e){e[e.CallServerMethod=0]="CallServerMethod"}(n||(n={}));let o=window.MILLENNIUM_PLUGIN_SETTINGS_STORE[pluginName],i=`Millennium.Internal.IPC.[${pluginName}]`;const a={DropDown:["string","number","boolean"],NumberTextInput:["number"],StringTextInput:["string"],FloatTextInput:["number"],CheckBox:["boolean"],NumberSlider:["number"],FloatSlider:["number"]};function r(e,t,o){return MILLENNIUM_BACKEND_IPC.postMessage(n.CallServerMethod,{pluginName:e,methodName:"__builtins__.__update_settings_value__",argumentList:{name:t,value:o}})}o.ignoreProxyFlag=!1,async function(){for(;"undefined"==typeof MainWindowBrowserManager;)await new Promise(e=>setTimeout(e,0));MainWindowBrowserManager?.m_browser?.on("message",(e,t)=>{if(e!==i)return;const{name:n,value:a}=JSON.parse(t);o.ignoreProxyFlag=!0,o.settingsStore[n]=a,r(pluginName,n,a),o.ignoreProxyFlag=!1})}();const s=e=>new Proxy(e,{set(e,t,n){if(!(t in e))throw new TypeError(`Property ${String(t)} does not exist on plugin settings`);const s=a[e[t].type],l=e[t]?.range;if(s.includes("number")&&"number"==typeof n&&(l&&(n=function(e,t,n){return Math.max(t,Math.min(n,e))}(n,l[0],l[1])),n||(n=0)),!s.includes(typeof n))throw new TypeError(`Expected ${s.join(" or ")}, got ${typeof n}`);return e[t].value=n,((e,t)=>{o.ignoreProxyFlag||(r(pluginName,e,t),"undefined"!=typeof MainWindowBrowserManager&&MainWindowBrowserManager?.m_browser?.PostMessage(i,JSON.stringify({name:e,value:t})))})(String(t),n),!0},get:(e,t)=>"__raw_get_internals__"===t?e:t in e?e[t].value:void 0});o.DefinePluginSetting=s,o.settingsStore=s({})}InitializePlugins();const __call_server_method__=(e,t)=>Millennium.callServerMethod(pluginName,e,t);function __wrapped_callable__(e){return e.startsWith("webkit:")?MILLENNIUM_API.callable((e,t)=>MILLENNIUM_API.__INTERNAL_CALL_WEBKIT_METHOD__(pluginName,e,t),e.replace(/^webkit:/,"")):MILLENNIUM_API.callable(__call_server_method__,e)}let PluginEntryPointMain=function(){/* livery stint: after two hours of one game without a break, one quiet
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

const main = async function () {
    setInterval(check, CHECK);
    check();
}

return {default:main};
};function ExecutePluginModule(){let e=window.MILLENNIUM_PLUGIN_SETTINGS_STORE[pluginName];e.OnPluginConfigChange=function(t,n,o){t in e.settingsStore&&(e.ignoreProxyFlag=!0,e.settingsStore[t]=o,e.ignoreProxyFlag=!1)},MILLENNIUM_BACKEND_IPC.postMessage(0,{pluginName:pluginName,methodName:"__builtins__.__millennium_plugin_settings_parser__"}).then(async t=>{"string"==typeof t.returnValue&&(e.ignoreProxyFlag=!0,e.settingsStore=e.DefinePluginSetting(Object.fromEntries(JSON.parse(atob(t.returnValue)).map(e=>[e.functionName,e]))),e.ignoreProxyFlag=!1);let n=PluginEntryPointMain();Object.assign(window.PLUGIN_LIST[pluginName],{...n,__millennium_internal_plugin_name_do_not_use_or_change__:pluginName});let o=await n.default();var i;o&&(i=o)&&void 0!==i.title&&void 0!==i.icon&&void 0!==i.content?(window.MILLENNIUM_SIDEBAR_NAVIGATION_PANELS[pluginName]=o,MILLENNIUM_BACKEND_IPC.postMessage(1,{pluginName:pluginName})):console.warn(`Plugin ${pluginName} does not contain proper SidebarNavigation props and therefor can't be mounted by Millennium. Please ensure it has a title, icon, and content.`)})}ExecutePluginModule();