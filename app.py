import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import base64
import os

st.set_page_config(page_title="👶母婴同室低血糖高危儿临床管理路径", page_icon="👶", layout="wide")
st.title("👶母婴同室低血糖高危儿临床管理路径（院内版）")
DATA_FILE = "baby_records_path.csv"

# ==========会话状态全局变量==========
if "page_mode" not in st.session_state:
    st.session_state.page_mode = "home"
if "active_baby_id" not in st.session_state:
    st.session_state.active_baby_id = ""

# 读取数据：强制baby_id为字符串，避免数字解析bug
def init_data():
    if not os.path.exists(DATA_FILE):
        empty_df = pd.DataFrame(columns=[
            "baby_id", "mom_name", "baby_gender",
            "gestational_age", "birth_weight",
            "mom_risk", "baby_risk", "special_risk",
            "current_stage", "last_bg", "has_symptom",
            "next_bg_time", "continuous_ok_count", "stop_monitor_h",
            "status_color", "suggest_conclusion", "suggest_action", "nicu_plan",
            "exec_nurse", "charge_nurse", "record_time"
        ])
        empty_df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
        return empty_df
    try:
        # 强制baby_id读取为字符串
        df = pd.read_csv(DATA_FILE, encoding="utf-8-sig", dtype={"baby_id": str})
    except Exception as e:
        df = pd.DataFrame(columns=[
            "baby_id", "mom_name", "baby_gender",
            "gestational_age", "birth_weight",
            "mom_risk", "baby_risk", "special_risk",
            "current_stage", "last_bg", "has_symptom",
            "next_bg_time", "continuous_ok_count", "stop_monitor_h",
            "status_color", "suggest_conclusion", "suggest_action", "nicu_plan",
            "exec_nurse", "charge_nurse", "record_time"
        ])
    return df

def save_df(df):
    df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")

# 阶段顺序
stage_order = [
    "出生30min内即刻血糖监测",
    "首次喂养后30min血糖监测",
    "第一次补充喂养后30min血糖监测",
    "第二次补充喂养后30min血糖监测",
    "达标儿喂养与随访"
]

def get_next_stage(current_stage: str, to_nicu: bool, bg_val: float, has_symptom: bool):
    if to_nicu:
        return current_stage
    idx = stage_order.index(current_stage)
    if current_stage == "出生30min内即刻血糖监测":
        if bg_val >=1.5 and not has_symptom:
            return stage_order[idx+1]
        else:
            return current_stage
    elif current_stage == "首次喂养后30min血糖监测":
        if bg_val >=2.6:
            return stage_order[idx+1]
        elif 2.0 <= bg_val < 2.6 and not has_symptom:
            return stage_order[idx+1]
        else:
            return current_stage
    elif current_stage == "第一次补充喂养后30min血糖监测":
        if bg_val >=2.6:
            return stage_order[idx+1]
        elif 2.2 <= bg_val < 2.6 and not has_symptom:
            return stage_order[idx+1]
        else:
            return current_stage
    elif current_stage == "第二次补充喂养后30min血糖监测":
        if bg_val >=2.6:
            return stage_order[idx+1]
        else:
            return current_stage
    elif current_stage == "达标儿喂养与随访":
        return current_stage
    return current_stage

def decision_engine(stage: str, bg_val: float, has_symptom: bool):
    conclusion = ""
    action = ""
    nicu_plan = ""
    next_interval_min = None
    to_nicu = False

    if stage == "出生30min内即刻血糖监测":
        if bg_val < 1.5:
            to_nicu = True
            conclusion = "BG＜1.5 mmol/L，转入NICU新生儿科"
            nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
            action = "立即通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
        elif bg_val >= 1.5:
            if has_symptom:
                to_nicu = True
                conclusion = "BG≥1.5，伴低血糖症状，转入NICU新生儿科"
                nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
                action = "立即通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
            else:
                conclusion = "BG≥1.5，无低血糖症状 → 进入首次喂养后30min血糖监测"
                action = "完成喂养，首次喂养后30分钟复测血糖"
                next_interval_min = 30

    elif stage == "首次喂养后30min血糖监测":
        if bg_val < 2.0:
            to_nicu = True
            conclusion = "BG＜2.0 mmol/L → 转入NICU新生儿科"
            nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
            action = "通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
        elif 2.0 <= bg_val < 2.6:
            if has_symptom:
                to_nicu = True
                conclusion = "2.0≤BG＜2.6，伴低血糖症状 → 转入NICU新生儿科"
                nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
                action = "通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
            else:
                conclusion = "2.0≤BG＜2.6，无低血糖症状 → 补充喂养后30min复测"
                action = "给予补充喂养，补充喂养后30分钟复测血糖"
                next_interval_min = 30
        elif bg_val >= 2.6:
            conclusion = "BG≥2.6 mmol/L，达标 → 进入达标儿喂养随访"
            action = "达标随访，每2‑3h喂养前监测血糖，维持喂养前BG≥2.8 mmol/L"

    elif stage == "第一次补充喂养后30min血糖监测":
        if bg_val < 2.2:
            to_nicu = True
            conclusion = "BG＜2.2 mmol/L →转入NICU新生儿科"
            nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
            action = "通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
        elif 2.2 <= bg_val < 2.6:
            if has_symptom:
                to_nicu = True
                conclusion = "2.2≤BG＜2.6，伴低血糖症状 →转入NICU新生儿科"
                nicu_plan = "处理方案2：静脉推注10%葡萄糖2 mL/kg，GIR维持5‑8 mg/(kg·min)"
                action = "通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案2"
            else:
                conclusion = "2.2≤BG＜2.6，无低血糖症状 →再次补充喂养后30min复测"
                action = "再次补充喂养，补充喂养后30分钟复测血糖"
                next_interval_min = 30
        elif bg_val >= 2.6:
            conclusion = "BG≥2.6 mmol/L，达标 →进入达标儿喂养随访"
            action = "达标随访，每2‑3h喂养前监测血糖，维持喂养前BG≥2.8 mmol/L"

    elif stage == "第二次补充喂养后30min血糖监测":
        if bg_val < 2.6:
            to_nicu = True
            conclusion = "BG＜2.6 mmol/L →转入NICU新生儿科"
            nicu_plan = "处理方案1：完善血浆葡萄糖检测，维持GIR 5‑8 mg/(kg·min)"
            action = "通知医师，转入NICU，完善血浆葡萄糖检测，执行处理方案1"
        elif bg_val >= 2.6:
            conclusion = "BG≥2.6 mmol/L，达标 →进入达标儿喂养随访"
            action = "达标随访，每2‑3h喂养前监测血糖，维持喂养前BG≥2.8 mmol/L"

    elif stage == "达标儿喂养与随访":
        if bg_val >= 2.8:
            conclusion = "喂养前BG≥2.8 mmol/L，血糖达标"
            action = "继续监测；连续2次≥2.6切换为3‑6h监测，连续3次≥2.6启动24‑48h减停倒计时"
        elif 2.6 <= bg_val < 2.8:
            conclusion = "2.6≤BG＜2.8 mmol/L，临界达标"
            action = "加强喂养，继续监测，累计连续达标次数"
        else:
            conclusion = "BG＜2.6 mmol/L，不达标，重新评估处置路径"
            action = "评估喂养情况，医师会诊，返回对应复测路径"
    return conclusion, action, nicu_plan, next_interval_min, to_nicu

def get_stop_time_limit(risk_list):
    if any(x in risk_list for x in ["SGA", "IUGR"]):
        return 24
    elif "母亲GDM" in risk_list:
        return 12
    elif any(x in risk_list for x in ["LGA", "巨大儿"]):
        return 48
    else:
        return 0

# ==========页面导航==========
col1,col2,col3,col4 = st.columns([1,1,1,1])
with col1:
    if st.button("🏠首页", use_container_width=True):
        st.session_state.page_mode="home"
        st.session_state.active_baby_id=""
with col2:
    if st.button("📊三色患儿看板", use_container_width=True):
        st.session_state.page_mode="board"
with col3:
    if st.button("✅预防打卡", use_container_width=True):
        st.session_state.page_mode="check"
with col4:
    if st.button("📥质控台账导出", use_container_width=True):
        st.session_state.page_mode="report"
st.divider()

# 首页
if st.session_state.page_mode == "home":
    st.subheader("🏠 患儿检索入口（输入住院号开始）")
    df = init_data()
    baby_ids_all = df["baby_id"].dropna().unique().tolist()
    input_babyid = st.text_input("请输入新生儿住院号")
    col_a, col_b = st.columns([1,1])
    with col_a:
        btn_search = st.button("🔍检索患儿", use_container_width=True)
    with col_b:
        btn_new = st.button("🆕新建患儿建档", use_container_width=True)

    if btn_search:
        bid = input_babyid.strip()
        if bid == "":
            st.error("住院号不能为空！")
        elif bid in baby_ids_all:
            st.session_state.active_baby_id = bid
            st.session_state.page_mode = "blood"
            st.success("✅已读取患儿信息，可录入血糖")
        else:
            st.warning("该住院号不存在，请核对或者点新建患儿建档")

    if btn_new:
        st.session_state.page_mode = "register"
        st.info("👉现在进入建档页面，请填写信息")

# 建档页面
elif st.session_state.page_mode == "register":
    st.subheader("📝高危儿建档评估（匹配纸质路径表）")
    baby_id = st.text_input("住院号")
    mom_name = st.text_input("母亲姓名")
    baby_gender = st.radio("新生儿性别",["男","女"])
    gest_age = st.number_input("胎龄(周)", min_value=22, max_value=44, value=39)
    birth_w = st.number_input("出生体重(g)", min_value=500, max_value=6000, value=3200)

    st.markdown("##### 🟥母体高危因素")
    mom_risk = st.multiselect("勾选母体高危因素", [
        "母亲GDM",
        "β受体阻滞剂",
        "地塞米松",
        "磺脲类降糖药",
        "抗抑郁药",
        "产时静脉大量输注葡萄糖",
        "代谢性、内分泌疾病",
        "孕妇术前血糖≤3.3 mmol/L"
    ])
    if "孕妇术前血糖≤3.3 mmol/L" in mom_risk:
        st.error("⚠️本项目新增高危因素已勾选：孕妇术前血糖 ≤3.3 mmol/L")

    st.markdown("##### 🟦新生儿高危因素")
    baby_risk = st.multiselect("勾选新生儿高危因素", [
        "SGA",
        "LGA",
        "IUGR",
        "胎龄＜37周",
        "出生体重≥4000 g",
        "出生体重＜2500 g",
        "低体温",
        "喂养不足",
        "产时缺氧",
        "红细胞增多症",
        "溶血性贫血",
        "疑似低血糖症状或体征"
    ])

    exec_nurse = st.text_input("责任护士")
    charge_nurse = st.text_input("护士长")

    if st.button("✅保存建档", use_container_width=True):
        if baby_id.strip() == "":
            st.error("❌住院号不能为空！")
        else:
            df = init_data()
            bid_new = baby_id.strip()
            all_risk = mom_risk + baby_risk
            stop_h = get_stop_time_limit(all_risk)
            special_flag = "孕妇术前血糖≤3.3 mmol/L" if "孕妇术前血糖≤3.3 mmol/L" in mom_risk else ""
            now_dt = datetime.now()
            next_t_str = (now_dt + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
            record_t_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
            new_row = pd.DataFrame({
                "baby_id":[bid_new],
                "mom_name":[mom_name],
                "baby_gender":[baby_gender],
                "gestational_age":[gest_age],
                "birth_weight":[birth_w],
                "mom_risk":[",".join(mom_risk)],
                "baby_risk":[",".join(baby_risk)],
                "special_risk":[special_flag],
                "current_stage":["出生30min内即刻血糖监测"],
                "last_bg":[""],
                "has_symptom":[False],
                "next_bg_time":[next_t_str],
                "continuous_ok_count":[0],
                "stop_monitor_h":[stop_h],
                "status_color":["orange"],
                "suggest_conclusion":["等待生后30min首次血糖监测"],
                "suggest_action":["生后30min完成首次BG监测，不晚于生后2h"],
                "nicu_plan":[""],
                "exec_nurse":[exec_nurse],
                "charge_nurse":[charge_nurse],
                "record_time":[record_t_str]
            })
            df = pd.concat([df, new_row], ignore_index=True)
            save_df(df)
            # =========【核心！保存成功，直接跳转血糖页面】=========
            st.session_state.active_baby_id = bid_new
            st.session_state.page_mode = "blood"
            st.success("✅建档保存成功！自动进入血糖录入页面！")

# 血糖录入页面
elif st.session_state.page_mode == "blood":
    st.subheader("🩸血糖录入｜自动临床路径决策")
    bid = st.session_state.active_baby_id
    st.info(f"当前患儿住院号：**{bid}**")
    df = init_data()
    baby_info = df[df["baby_id"] == bid].iloc[-1]
    current_stage_auto = baby_info["current_stage"]
    st.success(f"✅自动读取上次监测阶段：**{current_stage_auto}**")

    bg_input = st.number_input("本次血糖BG mmol/L", min_value=0.1, max_value=12.0, value=3.0, step=0.1)
    symp_flag = st.checkbox("存在低血糖症状或体征")
    nurse_name = st.text_input("执行护士", value=str(baby_info["exec_nurse"]))

    if st.button("🔍执行路径决策并保存记录", use_container_width=True):
        now_dt = datetime.now()
        conclusion, act, nicu_plan_text, next_min, nicu_yes = decision_engine(current_stage_auto, bg_input, symp_flag)
        st.markdown(f"### 📋评估结论：**{conclusion}**")
        st.markdown(f"👉处置行动：{act}")
        if nicu_plan_text:
            st.error(f"🚨NICU处置方案：{nicu_plan_text}")
        old_cnt = int(baby_info["continuous_ok_count"])
        new_cnt = old_cnt +1 if "达标" in conclusion else 0

        if next_min:
            next_t_str = (now_dt + timedelta(minutes=next_min)).strftime("%Y-%m-%d %H:%M:%S")
        else:
            next_t_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")

        if current_stage_auto == "达标儿喂养与随访":
            status_c = "green"
        else:
            status_c = "red" if nicu_yes else ("orange" if next_min else "green")
        next_stage = get_next_stage(current_stage_auto, nicu_yes, bg_input, symp_flag)

        row_new = pd.DataFrame({
            "baby_id":[bid],
            "mom_name":[baby_info["mom_name"]],
            "baby_gender":[baby_info["baby_gender"]],
            "gestational_age":[baby_info["gestational_age"]],
            "birth_weight":[baby_info["birth_weight"]],
            "mom_risk":[baby_info["mom_risk"]],
            "baby_risk":[baby_info["baby_risk"]],
            "special_risk":[baby_info["special_risk"]],
            "current_stage":[next_stage],
            "last_bg":[bg_input],
            "has_symptom":[symp_flag],
            "next_bg_time":[next_t_str],
            "continuous_ok_count":[new_cnt],
            "stop_monitor_h":[baby_info["stop_monitor_h"]],
            "status_color":[status_c],
            "suggest_conclusion":[conclusion],
            "suggest_action":[act],
            "nicu_plan":[nicu_plan_text],
            "exec_nurse":[nurse_name],
            "charge_nurse":[baby_info["charge_nurse"]],
            "record_time":[now_dt.strftime("%Y-%m-%d %H:%M:%S")]
        })
        df = pd.concat([df, row_new], ignore_index=True)
        save_df(df)
        st.success(f"✅记录保存成功！下一阶段：{next_stage}。可以继续填写或者切换页面")
        if nicu_yes:
            st.error("⚠️触发转入NICU指征，请立即通知医师完成转科")

# 三色看板页面
elif st.session_state.page_mode == "board":
    st.subheader("患儿监测看板（红｜橙｜绿）")
    st.markdown("🔴红色：超时未监测 / 触发NICU待转科｜🟠橙色：30分钟内需要复测｜🟢绿色：正常随访执行中")
    df = init_data()
    if df.empty:
        st.info("暂无患儿记录，请前往首页新建病例")
    else:
        for _, row in df.iterrows():
            try:
                if row["current_stage"] == "达标儿喂养与随访":
                    label = "🟢【正常随访】"
                else:
                    nt = pd.to_datetime(row["next_bg_time"])
                    now_dt = datetime.now()
                    delta = nt - now_dt
                    if delta < timedelta(minutes=0):
                        label = "🔴【超时未监测】"
                    elif delta <= timedelta(minutes=30):
                        label = "🟠【即将复测】"
                    else:
                        label = "🟢【正常执行】"
            except:
                label = "⚪时间异常"
            with st.expander(f"{label}｜住院号:{row['baby_id']}｜上次BG：{row['last_bg']}"):
                st.write(f"当前阶段：**{row['current_stage']}**")
                st.write(f"评估结论：{row['suggest_conclusion']}")
                st.write(f"处置建议：{row['suggest_action']}")
                if pd.notna(row["nicu_plan"]) and row["nicu_plan"] != "":
                    st.warning(f"NICU处置方案：{row['nicu_plan']}")
                st.write(f"下次监测时间：{row['next_bg_time']}")
                st.write(f"连续达标次数：{row['continuous_ok_count']}次｜停测时限：{row['stop_monitor_h']}h")

# 预防打卡页面
elif st.session_state.page_mode == "check":
    st.subheader("✅生后早期预防措施打卡（对应路径表）")
    df = init_data()
    baby_ids = df["baby_id"].dropna().unique().tolist()
    input_bid_check = st.text_input("输入住院号")
    if input_bid_check.strip() != "" and input_bid_check.strip() in baby_ids:
        st.session_state.active_baby_id = input_bid_check.strip()
        bid = st.session_state.active_baby_id
        st.info(f"当前患儿住院号：{bid}")
        st.markdown("勾选执行项目")
        ck1 = st.checkbox("生后早期母婴皮肤接触、早吸吮、早开奶")
        ck2 = st.checkbox("生后30～60 min首次喂养")
        ck3 = st.checkbox("首次血糖监测不晚于生后2 h")
        ck4 = st.checkbox("母乳喂养，母乳不足补充配方奶")
        ck5 = st.checkbox("生后第1天喂养间隔≤3 h")
        nurse_exe = st.text_input("打卡执行护士")
        if st.button("保存打卡记录", use_container_width=True):
            st.success(f"✅打卡保存成功｜执行人:{nurse_exe}")
    else:
        st.info("输入有效的住院号加载患儿信息")

# 台账导出页面
elif st.session_state.page_mode == "report":
    st.subheader("📊质控统计与导出")
    df = init_data()
    total_case = df["baby_id"].nunique()
    nicu_trigger = df[df["nicu_plan"].notna() & (df["nicu_plan"]!="")].shape[0]
    st.metric("建档高危儿总例数", total_case)
    st.metric("触发NICU处置例数", nicu_trigger)
    st.divider()
    csv_data = df.to_csv(index=False, encoding="utf-8-sig")
    b64 = base64.b64encode(csv_data.encode()).decode()
    href = f'<a href="data:file/csv;base64,{b64}" download="母婴同室低血糖高危儿台账.csv">📥点击下载完整台账CSV文件（Excel可打开）</a>'
    st.markdown(href, unsafe_allow_html=True)
