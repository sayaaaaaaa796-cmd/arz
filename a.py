import os, logging, requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ConversationHandler, filters

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

API_KEY = os.getenv("SIMURU_API_KEY")
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
BASE = "https://simuru.com/api"

def api(path, params=None):
    p = {"apikey": API_KEY}
    if params: p.update(params)
    try:
        r = requests.get(BASE + path, params=p, timeout=20)
        return r.json()
    except Exception as e:
        return {"success":False,"message":str(e)}

rp = lambda n: f"Rp {int(n or 0):,}".replace(",",".")

M, CTRY, SVC, OPR, BUY, ACTIVE, RENT_C, RENT_D, EXT, REA, SMM_P, SMM_S, SMM_T, SMM_Q, SMM_ST, GML, EML_S, EML_D, EML_C, DEP = range(20)

kb_home = InlineKeyboardMarkup([
    [InlineKeyboardButton("📱 OTP Once", callback_data="m_otp"), InlineKeyboardButton("🔑 Rental", callback_data="m_rent")],
    [InlineKeyboardButton("📦 Multi", callback_data="m_multi"), InlineKeyboardButton("⏳ Extend", callback_data="m_ext")],
    [InlineKeyboardButton("♻️ Reactivate", callback_data="m_rea"), InlineKeyboardButton("🚀 SMM", callback_data="m_smm")],
    [InlineKeyboardButton("📧 Gmail", callback_data="m_gml"), InlineKeyboardButton("📮 Email", callback_data="m_eml")],
    [InlineKeyboardButton("💳 Deposit", callback_data="m_dep"), InlineKeyboardButton("📦 Active", callback_data="m_act")],
    [InlineKeyboardButton("📜 History", callback_data="m_his"), InlineKeyboardButton("💰 Balance", callback_data="m_bal")]
])
kb_back = InlineKeyboardMarkup([[InlineKeyboardButton("« Home", callback_data="home")]])

async def start(u,c):
    p = api("/profile")
    bal = p["data"]["balance_formatted"] if p["success"] else "0"
    await u.message.reply_text(f"🛒 *SIMURU V3 ALL IN*\n💳 `{bal}`", reply_markup=kb_home, parse_mode="Markdown")
    return M

async def home(u,c): await u.callback_query.answer(); await u.callback_query.edit_message_text("Home", reply_markup=kb_home); return M

async def router(u, c):
    q = u.callback_query
    await q.answer()
    d = q.data
    
    if d == "m_bal":
        r = api("/balance")
        await q.edit_message_text(f"💰 `{r['data']['balance_formatted']}`", reply_markup=kb_home, parse_mode="Markdown")
        return M
        
    elif d == "m_otp":
        r = api("/countries")
        rows = [[InlineKeyboardButton(x["name"], callback_data=f"cty_{x['id']}")] for x in r["data"]]
        rows.append([InlineKeyboardButton("« Home", callback_data="home")])
        await q.edit_message_text("🌍 *1. Country OTP*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return CTRY
        
    elif d == "m_multi":
        r = api("/multi-order/options")
        data = r["data"]
        rows = [[InlineKeyboardButton(f"{o['label']} | {o['price_formatted']} | Stok:{o['count']}", callback_data=f"mul_{o['duration_hours']}")] for o in data["options"]]
        rows.append([InlineKeyboardButton("« Home", callback_data="home")])
        await q.edit_message_text(f"📦 *{data['service_name']}*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return M
        
    elif d == "m_ext":
        r = api("/orders/active")
        data = [x for x in r["data"] if x.get("type") == "rental"]
        if not data:
            await q.edit_message_text("⏳ Empty", reply_markup=kb_back)
            return M
        rows = [[InlineKeyboardButton(f"ID:{x['id']} {x['service_name']}", callback_data=f"ext_{x['id']}")] for x in data[:20]]
        rows.append([InlineKeyboardButton("« Home", callback_data="home")])
        await q.edit_message_text("⏳ *Extend*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return EXT

    elif d == "m_act":
        r = api("/orders/active")
        if not r["data"]:
            await q.edit_message_text("📦 Empty", reply_markup=kb_back)
            return M
        rows = [[InlineKeyboardButton(f"{x['service_name']} {x['phone_number']} {x['remaining_label']}", callback_data=f"act_{x['id']}")] for x in r["data"]]
        rows.append([InlineKeyboardButton("« Home", callback_data="home")])
        await q.edit_message_text("📦 *Active*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return ACTIVE
    
    return M

    if d=="m_rea": r=api("/orders-history",{"limit":20}); rows=[[InlineKeyboardButton(f"ID:{x['id']} {x['service_name']}", callback_data=f"rea_{x['id']}")] for x in r["data"][:20] if x.get("can_reactivate")]+[[InlineKeyboardButton("« Home",callback_data="home")]]; await q.edit_message_text("♻️ *Reactivate*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return REA
    if d=="m_smm": r=api("/smm/platforms"); rows=[[InlineKeyboardButton(f"{x['platform']} | {rp(x['min_price'])}/1k", callback_data=f"smp_{x['platform']}")] for x in r["data"]]+[[InlineKeyboardButton("🔍 Status",callback_data="smm_st"),InlineKeyboardButton("« Home",callback_data="home")]]; await q.edit_message_text("🚀 *SMM*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return SMM_P
    if d=="m_gml": r=api("/gmail/stock"); d=r["data"]; kb=InlineKeyboardMarkup([[InlineKeyboardButton("🛒 Buy", callback_data="gml_buy")],[InlineKeyboardButton("📜 Orders",callback_data="gml_ord")],[InlineKeyboardButton("« Home",callback_data="home")]]); await q.edit_message_text(f"📧 *Gmail*\nPrice:`{rp(d['price'])}`\nStock:`{d['stock_available']}`", reply_markup=kb, parse_mode="Markdown"); return M
    if d=="m_eml": sites=["telegram.com","instagram.com","gmail.com","whatsapp.com"]; rows=[[InlineKeyboardButton(s,callback_data=f"ems_{s}")] for s in sites]+[[InlineKeyboardButton("« Home",callback_data="home")]]; await q.edit_message_text("📮 *Email Rent*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return EML_S
    if d=="m_dep": await q.edit_message_text("💳 *Deposit QRIS*\nMin 2000\nSend amount:", reply_markup=kb_back, parse_mode="Markdown"); return DEP
    if d=="m_act": r=api("/orders/active");
        if not r["data"]: await q.edit_message_text("📦 Empty", reply_markup=kb_back); return M
        rows=[[InlineKeyboardButton(f"{x['service_name']} {x['phone_number']} {x['remaining_label']}", callback_data=f"act_{x['id']}")] for x in r["data"]]+[[InlineKeyboardButton("« Home",callback_data="home")]]; await q.edit_message_text("📦 *Active*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return ACTIVE
    return M

async def ctry_svc(u,c): q=u.callback_query; await q.answer(); cid=int(q.data.split("_")[1]); c.user_data["cid"]=cid; r=api("/services"); rows=[[InlineKeyboardButton(f"{x['service_name']} | {x['service_id']}", callback_data=f"svc_{x['service_id']}")] for x in r["data"][:30]]+[[InlineKeyboardButton("« Back", callback_data="m_otp")]]; await q.edit_message_text("📱 *2. Service*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return SVC
async def svc_opr(u,c): q=u.callback_query; await q.answer(); sid=q.data.split("_")[1]; cid=c.user_data["cid"]; c.user_data["sid"]=sid; r=api(f"/services/{sid}/countries/{cid}/operators"); d=r["data"];
    if not d.get("supports_selection", False): return await confirm_buy(q,c,"random")
    rows=[[InlineKeyboardButton(o['label'], callback_data=f"opr_{o['value']}")] for o in d["operators"]]+[[InlineKeyboardButton("Any",callback_data="opr_random"),InlineKeyboardButton("« Back", callback_data=f"cty_{cid}")]]; await q.edit_message_text("📡 *3. Operator*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return OPR
async def opr_cb(u,c): await u.callback_query.answer(); return await confirm_buy(u.callback_query,c,u.callback_query.data.split("_")[1])
async def confirm_buy(q,c,op): c.user_data["op"]=op; r=api("/order/create",{"service_id":c.user_data["sid"],"country_id":c.user_data["cid"],"operator":op,"dry_run":1}); kb=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Buy",callback_data="buy_yes")],[InlineKeyboardButton("❌ Cancel",callback_data="home")]]); await q.edit_message_text(f"*Confirm*\nPrice:`{rp(r['data']['price'])}` Op:`{op}`", reply_markup=kb, parse_mode="Markdown"); return BUY
async def buy_yes(u,c): q=u.callback_query; await q.answer(); r=api("/order/create",{"service_id":c.user_data["sid"],"country_id":c.user_data["cid"],"operator":c.user_data["op"]}); t=f"✅ `{r['data']['phone_number']}` | {rp(r['data']['price'])}" if r["success"] else f"❌ {r['message']}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M

async def rct_svc(u,c): q=u.callback_query; await q.answer(); cid=int(q.data.split("_")[1]); c.user_data["rcid"]=cid; r=api("/services"); rows=[[InlineKeyboardButton(x['service_name'], callback_data=f"rsv_{x['service_id']}")] for x in r["data"][:30]]+[[InlineKeyboardButton("« Back",callback_data="m_rent")]]; await q.edit_message_text("🔑 *2. Service Rental*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return RENT_D
async def rsv_dur(u,c): q=u.callback_query; await q.answer(); sid=q.data.split("_")[1]; c.user_data["rsid"]=sid; r=api("/rental/options",{"service_id":sid,"country_id":c.user_data["rcid"]}); rows=[[InlineKeyboardButton(f"{o['label']} | {o['price_formatted']} | Stok:{o['count']}", callback_data=f"rdt_{o['duration_hours']}")] for o in r["data"]]+[[InlineKeyboardButton("« Back", callback_data=f"rct_{c.user_data['rcid']}")]]; await q.edit_message_text("⏳ *3. Duration*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return RENT_D
async def rnt_buy(u,c): q=u.callback_query; await q.answer(); r=api("/rental/create",{"service_id":c.user_data["rsid"],"country_id":c.user_data["rcid"],"duration":int(q.data.split("_")[1]),"operator":"any"}); t=f"✅ `{r['data']['phone_number']}` | {r['data']['price_formatted']}" if r["success"] else f"❌ {r['message']}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M
async def mul_buy(u,c): q=u.callback_query; await q.answer(); r=api("/multi-order/create",{"duration":int(q.data.split("_")[1])}); t=f"✅ `{r['data']['phone_number']}` | {r['data']['price_formatted']}" if r["success"] else f"❌ {r['message']}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M
async def ext_cb(u,c): q=u.callback_query; await q.answer(); oid=int(q.data.split("_")[1]); c.user_data["eid"]=oid; r=api("/order/extend-options",{"order_id":oid}); rows=[[InlineKeyboardButton(f"+{o['label']} | {o['price_formatted']}", callback_data=f"extd_{o['duration_hours']}")] for o in r["data"]]+[[InlineKeyboardButton("« Back",callback_data="m_ext")]]; await q.edit_message_text(f"ID:{oid}", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return EXT
async def ext_do(u,c): q=u.callback_query; await q.answer(); r=api("/order/extend",{"order_id":c.user_data["eid"],"duration":int(q.data.split("_")[1])}); await q.edit_message_text("✅ Extended" if r["success"] else f"❌ {r['message']}", reply_markup=kb_back); return M
async def rea_cb(u,c): q=u.callback_query; await q.answer(); oid=int(q.data.split("_")[1]); c.user_data["rid"]=oid; r=api("/order/reactivate-options",{"order_id":oid}); rows=[[InlineKeyboardButton(f"{o['label']} | {o['price_formatted']}", callback_data=f"read_{o['duration_hours']}")] for o in r["data"]]+[[InlineKeyboardButton("« Back",callback_data="m_rea")]]; await q.edit_message_text(f"ID:{oid}", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return REA
async def rea_do(u,c): q=u.callback_query; await q.answer(); dur=int(q.data.split("_")[1]); params={"order_id":c.user_data["rid"]} if dur==0 else {"order_id":c.user_data["rid"],"duration":dur}; r=api("/order/reactivate",params); t=f"✅ `{r['data']['phone_number']}` | {r['data']['price_formatted']}" if r["success"] else f"❌ {r['message']}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M

async def smm_plf(u,c): q=u.callback_query; await q.answer(); plf=q.data.split("_",1)[1]; c.user_data["plf"]=plf; r=api("/smm/services",{"platform":plf,"limit":30}); rows=[[InlineKeyboardButton(f"{s['name'][:25]} | {rp(s['price'])}/1k", callback_data=f"sms_{s['id']}")] for s in r["data"]]+[[InlineKeyboardButton("« Back",callback_data="m_smm")]]; await q.edit_message_text(f"🚀 *{plf}*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return SMM_S
async def smm_svc(u,c): q=u.callback_query; await q.answer(); c.user_data["ssid"]=int(q.data.split("_")[1]); await q.edit_message_text("🔗 Send link/username:", reply_markup=kb_back, parse_mode="Markdown"); return SMM_T
async def smm_tgt(u,c): c.user_data["tgt"]=u.message.text.strip(); await u.message.reply_text("🔢 Send qty:", reply_markup=kb_back, parse_mode="Markdown"); return SMM_Q
async def smm_qty(u,c):
    if not u.message.text.isdigit(): await u.message.reply_text("Number only"); return SMM_Q
    r=api("/smm/order/create",{"service_id":c.user_data["ssid"],"target":c.user_data["tgt"],"quantity":int(u.message.text)}); t=f"✅ ID:`{r['data']['id']}` | {rp(r['data']['price'])}" if r["success"] else f"❌ {r['message']}"; await u.message.reply_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M
async def smm_st(u,c): await u.callback_query.answer(); await u.callback_query.edit_message_text("🚀 *Check SMM Status*\nSend ID:", reply_markup=kb_back); return SMM_ST
async def smm_st_h(u,c):
    if not u.message.text.isdigit(): await u.message.reply_text("ID number"); return SMM_ST
    r=api("/smm/order/status",{"order_id":int(u.message.text)}); t=f"Status:`{r['data']['status']}` Remains:`{r['data']['remains']}`" if r["success"] else f"❌ {r['message']}"; await u.message.reply_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M

async def gml_buy(u,c): q=u.callback_query; await q.answer(); r=api("/gmail/buy"); t=f"✅ `{r['data']['email_address']}`\nPass:`{r['data']['password']}` | {rp(r['data']['price'])}" if r["success"] else f"❌ {r['message']}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M
async def gml_ord(u,c): q=u.callback_query; await q.answer(); r=api("/gmail/orders",{"limit":10}); rows=[[InlineKeyboardButton(f"{x['email_address']} {x['status']}", callback_data=f"gmd_{x['id']}")] for x in r["data"]]+[[InlineKeyboardButton("« Back",callback_data="m_gml")]]; await q.edit_message_text("📜 *Gmail Orders*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return M
async def gml_det(u,c): q=u.callback_query; await q.answer(); r=api("/gmail/order/detail",{"order_id":int(q.data.split("_")[1])}); d=r["data"]; t=f"📧 `{d['email_address']}`\nPass:`{d['password']}` | {rp(d['price'])}"; await q.edit_message_text(t, reply_markup=kb_back, parse_mode="Markdown"); return M

async def eml_site(u,c): q=u.callback_query; await q.answer(); site=q.data.split("_",1)[1]; c.user_data["site"]=site; r=api("/email-rent/domains",{"site":site}); rows=[[InlineKeyboardButton(f"{d['domain']} | {rp(d['price'])} | Stok:{d['count']}", callback_data=f"emd_{d['domain']}")] for d in r["data"][:20]]+[[InlineKeyboardButton("« Back",callback_data="m_eml")]]; await q.edit_message_text("🏷️ *Domain*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown"); return EML_D
async def eml_buy(u,c): q=u.callback_query; await q.answer(); dom=q.data.split("_",1)[1]; r=api("/email-rent/create",{"site":c.user_data["site"],"domain":dom}); d=r["data"]; t=f"✅ `{d['email_address']}` | {rp(d['price'])}\nStatus:`{d['status']}`" if r["success"] else f"❌ {r['message']}"; kb=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Check Code",callback_data=f"emc_{d['id']}")],[InlineKeyboardButton("« Home",callback_data="home")]]) if r["success"] else kb_back; await q.edit_message_text(t, reply_markup=kb, parse_mode="Markdown"); return M
async def eml_chk(u,c): q=u.callback_query; await q.answer(); r=api("/email-rent/status",{"rental_id":int(q.data.split("_")[1])}); d=r["data"]; t=f"📮 `{d['email_address']}`\n🔑 `{d['code'] or '⏳ Waiting'}`" if r["success"] else f"❌ {r['message']}"; kb=InlineKeyboardMarkup([[InlineKeyboardButton("🔄",callback_data=f"emc_{q.data.split('_')[1]}")],[InlineKeyboardButton("« Home",callback_data="home")]]); await q.edit_message_text(t, reply_markup=kb, parse_mode="Markdown"); return M

async def dep_h(u,c):
    if not u.message.text.isdigit() or int(u.message.text)<2000: await u.message.reply_text("Min 2000"); return DEP
    r=api("/deposit/create",{"amount":int(u.message.text),"method":"qris"});
    if r["success"]: d=r["data"]; await u.message.reply_text(f"✅ ID:`{d['id']}`\nAmount:`{rp(d['amount'])}`\nQR:`{d['qr_string'][:20]}...`\nExpired:`{d['expired_at']}`",reply_markup=kb_back,parse_mode="Markdown")
    else: await u.message.reply_text(f"❌ {r['message']}", reply_markup=kb_back)
    return M

async def act_det(u,c): q=u.callback_query; await q.answer(); oid=int(q.data.split("_")[1]); r=api("/orders/active/detail",{"order_id":oid}); d=r["data"]; sms=d.get("sms_code","⏳ Waiting"); t=f"ID:`{oid}`\nNumber:`{d['phone_number']}`\nStatus:`{d['status']}`\nTime:`{d['remaining_label']}`\n\n📩 `{sms}`"; kb=InlineKeyboardMarkup([[InlineKeyboardButton("🔄",callback_data=f"act_{oid}")],[InlineKeyboardButton("❌ Cancel",callback_data=f"can_{oid}")],[InlineKeyboardButton("« Home",callback_data="home")]]); await q.edit_message_text(t, reply_markup=kb, parse_mode="Markdown"); return ACTIVE
async def can_cb(u,c): q=u.callback_query; await q.answer(); r=api("/order/cancel",{"order_id":int(q.data.split("_")[1])}); await q.edit_message_text("✅ Cancelled" if r["success"] else f"❌ {r['message']}", reply_markup=kb_back); return M

if __name__=="__main__":
    app=ApplicationBuilder().token(BOT_TOKEN).build()
    conv=ConversationHandler(
        entry_points=[CommandHandler("start",start),CallbackQueryHandler(home,pattern="^home$")],
        states={
            M:[CallbackQueryHandler(router,pattern="^m_"),CallbackQueryHandler(ctry_svc,pattern="^cty_"),CallbackQueryHandler(svc_opr,pattern="^svc_"),CallbackQueryHandler(rct_svc,pattern="^rct_"),CallbackQueryHandler(rsv_dur,pattern="^rsv_"),CallbackQueryHandler(ext_cb,pattern="^ext_[0-9]+$"),CallbackQueryHandler(rea_cb,pattern="^rea_[0-9]+$"),CallbackQueryHandler(act_det,pattern="^act_[0-9]+$"),CallbackQueryHandler(can_cb,pattern="^can_"),CallbackQueryHandler(eml_site,pattern="^ems_"),CallbackQueryHandler(eml_chk,pattern="^emc_"),CallbackQueryHandler(smm_plf,pattern="^smp_"),CallbackQueryHandler(smm_svc,pattern="^sms_"),CallbackQueryHandler(smm_st,pattern="^smm_st$"),CallbackQueryHandler(gml_buy,pattern="^gml_buy$"),CallbackQueryHandler(gml_ord,pattern="^gml_ord$"),CallbackQueryHandler(gml_det,pattern="^gmd_"),CallbackQueryHandler(mul_buy,pattern="^mul_")],
            CTRY:[CallbackQueryHandler(ctry_svc,pattern="^cty_")],SVC:[CallbackQueryHandler(svc_opr,pattern="^svc_")],OPR:[CallbackQueryHandler(opr_cb,pattern="^opr_")],BUY:[CallbackQueryHandler(buy_yes,pattern="^buy_yes$")],
            RENT_C:[CallbackQueryHandler(rct_svc,pattern="^rct_")],RENT_D:[CallbackQueryHandler(rsv_dur,pattern="^rsv_"),CallbackQueryHandler(rnt_buy,pattern="^rdt_")],
            EXT:[CallbackQueryHandler(ext_do,pattern="^extd_")],REA:[CallbackQueryHandler(rea_do,pattern="^read_")],
            SMM_P:[],SMM_S:[CallbackQueryHandler(smm_svc,pattern="^sms_")],SMM_T:[MessageHandler(filters.TEXT&~filters.COMMAND,smm_tgt)],SMM_Q:[MessageHandler(filters.TEXT&~filters.COMMAND,smm_qty)],SMM_ST:[MessageHandler(filters.TEXT&~filters.COMMAND,smm_st_h)],
            GML:[CallbackQueryHandler(gml_det,pattern="^gmd_")],EML_S:[CallbackQueryHandler(eml_site,pattern="^ems_")],EML_D:[CallbackQueryHandler(eml_buy,pattern="^emd_")],
            DEP:[MessageHandler(filters.TEXT&~filters.COMMAND,dep_h)],ACTIVE:[],
        },fallbacks=[CommandHandler("start",start)]
    )
    app.add_handler(conv); log.info("🚀 SIMURU V3 ALL FEATURES"); app.run_polling(drop_pending_updates=True)
EOF
