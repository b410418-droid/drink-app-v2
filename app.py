import json
from pathlib import Path

import streamlit as st


MENU_FILE = Path(__file__).with_name("menu.json")


def load_menu():
    with MENU_FILE.open(encoding="utf-8") as menu_file:
        data = json.load(menu_file)

    if not isinstance(data, dict):
        raise ValueError("menu.json 的最外層必須是物件。")
    if not isinstance(data.get("products"), list):
        raise ValueError("menu.json 必須包含 products 清單。")
    if not isinstance(data.get("order_fields", []), list):
        raise ValueError("order_fields 必須是清單。")

    for product in data["products"]:
        if not isinstance(product, dict) or not product.get("name"):
            raise ValueError("每個飲料品項都要有名稱。")
        if not isinstance(product.get("price"), (int, float)):
            raise ValueError(f"「{product['name']}」的價格必須是數字。")

    return data


def calculate_total_cups(items):
    return sum(item["quantity"] for item in items)


def calculate_total_amount(items):
    return sum(item["quantity"] * item["price"] for item in items)


def is_missing_required_value(value):
    return value is None or (isinstance(value, str) and not value.strip())


def render_order_field(order_field, index):
    label = order_field.get("label") or order_field.get("name", f"欄位 {index + 1}")
    key = f"order_field_{index}"

    if order_field.get("type") == "select":
        options = order_field.get("options", [])
        if not options:
            st.warning(f"「{label}」沒有選項，請在 menu.json 補上 options。")
            return ""
        return st.selectbox(label, options, key=key)

    if order_field.get("type") == "number":
        return st.number_input(label, value=0, step=1, key=key)

    return st.text_input(label, key=key)


st.set_page_config(page_title="班級飲料團購點單", page_icon="🥤")
st.title("🥤 班級飲料團購點單")
st.write("請查看菜單、填寫訂購資料，再送出訂單。")

try:
    menu = load_menu()
except (OSError, json.JSONDecodeError, ValueError) as error:
    st.error(f"無法讀取菜單設定：{error}")
    st.stop()

products = menu["products"]
order_fields = menu.get("order_fields", [])

st.subheader("飲料菜單")
if products:
    st.table(
        [{"飲料": product["name"], "價格": f"${product['price']:g}"} for product in products]
    )
else:
    st.info("目前菜單沒有飲料品項，請先在 menu.json 設定品項與價格。")

with st.form("drink_order"):
    st.subheader("訂購資料")
    customer_info = {}
    for index, order_field in enumerate(order_fields):
        field_name = order_field.get("name", f"欄位 {index + 1}")
        customer_info[field_name] = render_order_field(order_field, index)

    st.subheader("選擇飲料數量")
    quantities = {}
    for index, product in enumerate(products):
        quantities[product["name"]] = st.number_input(
            f"{product['name']}（${product['price']:g}）",
            min_value=0,
            max_value=99,
            value=0,
            step=1,
            key=f"quantity_{index}",
        )

    submitted = st.form_submit_button("送出訂單", disabled=not products)

if submitted:
    missing_fields = [
        order_field.get("label") or order_field.get("name", "訂購欄位")
        for index, order_field in enumerate(order_fields)
        if order_field.get("required", False)
        and is_missing_required_value(
            customer_info.get(order_field.get("name", f"欄位 {index + 1}"))
        )
    ]
    selected_items = [
        {
            "name": product["name"],
            "price": product["price"],
            "quantity": quantities[product["name"]],
        }
        for product in products
        if quantities[product["name"]] > 0
    ]

    if missing_fields:
        st.error("請填寫必填欄位：" + "、".join(missing_fields))
    elif not selected_items:
        st.error("請至少選擇一杯飲料。")
    else:
        order = {
            "customer_info": customer_info,
            "items": selected_items,
            "total_cups": calculate_total_cups(selected_items),
            "total_amount": calculate_total_amount(selected_items),
        }
        st.session_state.setdefault("orders", []).append(order)
        st.success("訂單已送出！")
        st.write("訂購資料：", order["customer_info"])
        st.write(
            "飲料：",
            "、".join(
                f"{item['name']} x {item['quantity']}"
                for item in order["items"]
            ),
        )
        st.write(f"總杯數：{order['total_cups']} 杯")
        st.write(f"應付金額：${order['total_amount']:g}")
