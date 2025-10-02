import streamlit as st
import pandas as pd
import io # <-- เพิ่ม Library นี้เข้ามา

# --- ฟังก์ชันสำหรับการคำนวณ (ย้ายมาไว้ข้างบนเพื่อให้เรียกใช้ง่าย) ---

# ฟังก์ชันสำหรับคำนวณปีตามกฎที่กำหนด
def generate_years_by_rule(row, rule_col, rules, end_limit, occasion_col_name, year_col_name):
    """
    คำนวณลิสต์ของปีสำหรับแต่ละแถวตามกฎที่ผู้ใช้กำหนด
    - row: แถวของ DataFrame
    - rule_col: ชื่อคอลัมน์ที่ใช้เป็นเงื่อนไข (เช่น 'ประเภท')
    - rules: Dictionary ที่เก็บกฎการคำนวณ (เช่น {'A': {'type': 'increment', 'value': 10}})
    - end_limit: ปี พ.ศ. สุดท้ายที่จะคำนวณ
    - occasion_col_name, year_col_name: ชื่อคอลัมน์จริงๆ ก่อนจะถูก rename
    """
    start_year = row[year_col_name]
    rule_key = row[rule_col]

    if rule_key not in rules:
        return []

    rule = rules[rule_key]

    if rule['type'] == 'increment':
        increment = rule['value']
        years = []
        calculated_year = start_year + increment
        while calculated_year <= end_limit:
            years.append(calculated_year)
            calculated_year += increment
        return years

    elif rule['type'] == 'anniversary':
        anniversary_years = rule['values']
        years = [start_year + ann_year for ann_year in anniversary_years if start_year + ann_year <= end_limit]
        return years
    
    return []


# --- ส่วน UI ของ Streamlit ---

st.title("เครื่องมือจัดการข้อมูลโอกาสและคำนวณปี 📅")

# --- ขั้นตอนที่ 1: อัปโหลดไฟล์ ---
st.sidebar.header("ขั้นตอนที่ 1: อัปโหลดและตั้งค่าไฟล์")
uploaded_file = st.sidebar.file_uploader(
    "เลือกไฟล์ CSV หรือ Excel",
    type=["csv", "xlsx", "xls"]
)

if uploaded_file is None:
    st.info("💡 กรุณาอัปโหลดไฟล์ข้อมูลเพื่อเริ่มต้นใช้งาน")
else:
    df_original = None
    try:
        if uploaded_file.name.endswith('.csv'):
            df_original = pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith(('.xls', '.xlsx')):
            xls = pd.ExcelFile(uploaded_file)
            sheet_names = xls.sheet_names
            selected_sheet = st.sidebar.selectbox("เลือกชีต:", sheet_names)
            df_original = pd.read_excel(uploaded_file, sheet_name=selected_sheet)
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการอ่านไฟล์: {e}")
        st.stop()
    
    st.success(f"อ่านไฟล์ '{uploaded_file.name}' สำเร็จแล้ว")
    st.subheader("ข้อมูลดิบจากไฟล์ที่อัปโหลด")
    with st.expander("คลิกเพื่อดู/ซ่อนตารางข้อมูลดิบ"):
        st.dataframe(df_original)

    df = df_original.copy()
    column_options = df.columns.tolist()

    # --- ขั้นตอนที่ 2: เลือกคอลัมน์และกรองข้อมูล ---
    st.sidebar.header("ขั้นตอนที่ 2: เลือกและกรองข้อมูล")
    
    st.sidebar.subheader("คอลัมน์หลักสำหรับการคำนวณ")
    occasion_col = st.sidebar.selectbox("เลือกคอลัมน์ 'Occasion' (ชื่อโอกาส)", options=column_options)
    year_col = st.sidebar.selectbox("เลือกคอลัมน์ 'Year' (ปีเริ่มต้น)", options=column_options)
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("คอลัมน์เพิ่มเติม (สำหรับแสดงผล)")
    day_col = st.sidebar.selectbox("เลือกคอลัมน์ 'Day' (วัน) (Optional)", options=["- ไม่เลือก -"] + column_options)
    month_col = st.sidebar.selectbox("เลือกคอลัมน์ 'Month' (เดือน) (Optional)", options=["- ไม่เลือก -"] + column_options)
    other_cols = st.sidebar.multiselect("เลือกคอลัมน์อื่น ๆ (Optional)", options=column_options)

    st.sidebar.markdown("---")
    st.sidebar.subheader("ตัวกรองข้อมูล (Optional)")
    filter_column_options = ["- ไม่ใช้ตัวกรอง -"] + column_options
    filter_col = st.sidebar.selectbox("เลือกคอลัมน์ที่ใช้กรองและกำหนดเงื่อนไข", options=filter_column_options)

    if filter_col != "- ไม่ใช้ตัวกรอง -":
        try:
            unique_values = sorted(df[filter_col].dropna().unique())
            selected_values = st.sidebar.multiselect(f"เลือกค่าจาก '{filter_col}'", options=unique_values, default=unique_values)
            if selected_values:
                df = df[df[filter_col].isin(selected_values)]
            else:
                st.sidebar.warning("ข้อมูลถูกกรองออกทั้งหมด")
                df = df.iloc[0:0]
        except Exception as e:
            st.sidebar.error(f"เกิดข้อผิดพลาดในการสร้างตัวกรอง: {e}")

    st.write(f"ข้อมูลถูกกรองเหลือ **{len(df)}** แถว จากทั้งหมด **{len(df_original)}** แถว")

    # --- ส่วนของการประมวลผล ---
    if not df.empty:
        df[year_col] = pd.to_numeric(df[year_col], errors='coerce')
        df.dropna(subset=[year_col], inplace=True)
        df[year_col] = df[year_col].astype(int)

        # --- ขั้นตอนที่ 3: ตั้งค่าการคำนวณ ---
        st.sidebar.header("ขั้นตอนที่ 3: ตั้งค่าการคำนวณ")
        rules = {}
        
        end_year_limit = st.sidebar.number_input(
            "คำนวณจนถึงปี พ.ศ. (ใช้กับทุกเงื่อนไข)",
            min_value=df[year_col].min() if not df.empty else 2500,
            value=2600, step=10
        )
        st.sidebar.markdown("---")

        if filter_col != "- ไม่ใช้ตัวกรอง -":
            st.sidebar.subheader("กำหนดกฎการคำนวณสำหรับแต่ละประเภท")
            values_to_configure = sorted(df[filter_col].dropna().unique())
            for value in values_to_configure:
                st.sidebar.markdown(f"**ตั้งค่าสำหรับ: `{value}`**")
                label_text = st.sidebar.text_input("ชื่อวาระโอกาส (Label)", value=f"วาระครบรอบสำหรับ {value}", key=f"label_{value}")
                rule_type = st.sidebar.radio("เลือกประเภทการคำนวณ", ("บวกเพิ่มทีละปี", "รอบปีพิเศษ"), key=f"type_{value}", horizontal=True)
                if rule_type == "บวกเพิ่มทีละปี":
                    increment_val = st.sidebar.number_input("บวกเพิ่ม (ปี)", min_value=1, value=10, step=1, key=f"inc_{value}")
                    rules[value] = {'type': 'increment', 'value': increment_val, 'label': label_text}
                else: 
                    anniversary_text = st.sidebar.text_input("ระบุรอบปี (คั่นด้วยจุลภาค ,)", value="25, 50, 75, 100", key=f"ann_{value}")
                    try:
                        anniversary_list = [int(x.strip()) for x in anniversary_text.split(',') if x.strip()]
                        rules[value] = {'type': 'anniversary', 'values': anniversary_list, 'label': label_text}
                    except ValueError:
                        st.sidebar.error("กรุณาป้อนตัวเลขที่ถูกต้อง คั่นด้วยจุลภาค")
                        rules[value] = {'type': 'anniversary', 'values': [], 'label': label_text}
        
        else:
            st.sidebar.subheader("ตั้งค่าการคำนวณ (แบบปกติ)")
            increment_year = st.sidebar.number_input("บวกเพิ่มทีละ (ปี)", min_value=1, value=10, step=1)
            label_text = st.sidebar.text_input("ชื่อวาระโอกาส (Label)", value=f"ครบรอบทุก {increment_year} ปี")
            rules['default'] = {'type': 'increment', 'value': increment_year, 'label': label_text}
            df['default_col'] = 'default'
            filter_col = 'default_col'

        # --- ส่วนของการคำนวณและแสดงผล ---
        st.subheader("ผลลัพธ์หลังการคำนวณ")
        df['ครบวาระโอกาส'] = df[filter_col].apply(lambda key: rules.get(key, {}).get('label', ''))
        df['Calculated_Years'] = df.apply(generate_years_by_rule, axis=1, args=(filter_col, rules, end_year_limit, occasion_col, year_col))

        df_exploded = df.explode('Calculated_Years').rename(columns={'Calculated_Years': 'Display_Year'})
        df_exploded.dropna(subset=['Display_Year'], inplace=True)
        df_exploded['Display_Year'] = df_exploded['Display_Year'].astype(int)

        display_columns = [occasion_col, 'Display_Year', 'ครบวาระโอกาส']
        if day_col != "- ไม่เลือก -": display_columns.append(day_col)
        if month_col != "- ไม่เลือก -": display_columns.append(month_col)
        if other_cols: display_columns.extend(other_cols)
        display_columns = [col for col in display_columns if col in df_exploded.columns]

        final_df = df_exploded[display_columns].rename(columns={occasion_col: 'Occasion'}).sort_values('Display_Year').reset_index(drop=True)
        st.dataframe(final_df)
        
        # --- ส่วนของการเลือกช่วงปีที่ต้องการแสดงผล ---
        st.header("เลือกช่วงปีที่ต้องการแสดงผล")
        if not final_df.empty:
            all_years = sorted(final_df['Display_Year'].unique().tolist())
            min_year, max_year = all_years[0], all_years[-1]
            selection_method = st.radio("เลือกวิธีการกำหนดช่วงปี:", ("ลากเพื่อเลือก (Slider)", "พิมพ์เพื่อระบุ (Manual Input)"), horizontal=True, label_visibility="collapsed")
            start_range, end_range = min_year, max_year
            if selection_method == "ลากเพื่อเลือก (Slider)":
                selected_range = st.slider("ลากเพื่อเลือกช่วงปี:", min_value=min_year, max_value=max_year, value=(min_year, max_year))
                start_range, end_range = selected_range
            else:
                col1, col2 = st.columns(2)
                with col1:
                    start_range = st.number_input("ปีเริ่มต้น", min_value=min_year, max_value=max_year, value=min_year, step=1)
                with col2:
                    end_range = st.number_input("ปีสิ้นสุด", min_value=start_range, max_value=max_year, value=max_year, step=1)
            filtered_df = final_df[(final_df['Display_Year'] >= start_range) & (final_df['Display_Year'] <= end_range)]
            st.write(f"ข้อมูลระหว่างปี **{start_range}** ถึง **{end_range}**")
            st.dataframe(filtered_df)
            
            # --- ส่วนของปุ่มดาวน์โหลด (ปรับปรุงใหม่ทั้งหมด) ---
            st.markdown("---")
            
            @st.cache_data
            def convert_df_to_excel(df_to_convert):
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df_to_convert.to_excel(writer, index=False, sheet_name='CalculatedData')
                processed_data = output.getvalue()
                return processed_data

            excel_data = convert_df_to_excel(filtered_df)

            st.download_button(
               label="📥 ดาวน์โหลดผลลัพธ์เป็นไฟล์ Excel",
               data=excel_data,
               file_name='calculated_years_data.xlsx', # <-- เปลี่ยนนามสกุลไฟล์
               mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', # <-- เปลี่ยน MIME type
            )
        else:
            st.warning("ไม่มีข้อมูลปีที่คำนวณได้ตามเงื่อนไขที่กำหนด")
    else:
        st.warning("ไม่มีข้อมูลให้แสดงผลหลังจากการกรอง")

# --- ส่วนของเครดิต ---
st.sidebar.markdown("---")
try:
    st.sidebar.image("handsome.jpg", use_column_width=True)
except Exception:
    pass
st.sidebar.markdown("Powered by **นายธนาคาร จักรธำรงค์ (เกมมี่)**")
st.sidebar.markdown("ติดต่อ `064-878-3639` หรือ `02-565-7972`")

