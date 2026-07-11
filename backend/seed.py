# ================================================================
#  seed.py — داده اولیه دیتابیس
#  اجرا: python seed.py
# ================================================================

from database import SessionLocal, create_tables, User, Module, Department, Permission
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"])

def seed():
    create_tables()
    db = SessionLocal()

    # ─── ماژول‌ها ───
    modules = [
        Module(id="workorder",  label="دستور کار",      icon="🔧", sort_order=1),
        Module(id="warehouse",  label="انبارداری",       icon="📦", sort_order=2),
        Module(id="production", label="تولید",           icon="🏭", sort_order=3),
        Module(id="finance",    label="مالی",            icon="💰", sort_order=4),
        Module(id="hr",         label="منابع انسانی",    icon="👥", sort_order=5),
    ]
    for m in modules:
        if not db.query(Module).filter_by(id=m.id).first():
            db.add(m)

    # ─── دپارتمان‌ها ───
    departments = [
        # workorder
        Department(id="mechanical",      module_id="workorder",  label="مکانیک",         icon="⚙️"),
        Department(id="electrical",      module_id="workorder",  label="برق",             icon="⚡"),
        Department(id="civil",           module_id="workorder",  label="عمران",           icon="🏗"),
        Department(id="instrumentation", module_id="workorder",  label="ابزار دقیق",      icon="📡"),
        # warehouse
        Department(id="main_store",      module_id="warehouse",  label="انبار مرکزی",     icon="🏭"),
        Department(id="spare_parts",     module_id="warehouse",  label="قطعات یدکی",      icon="🔩"),
        Department(id="chemical",        module_id="warehouse",  label="مواد شیمیایی",    icon="🧪"),
        Department(id="tools",           module_id="warehouse",  label="ابزار و تجهیزات", icon="🛠"),
        # production
        Department(id="line_a",          module_id="production", label="خط تولید A",      icon="1️⃣"),
        Department(id="line_b",          module_id="production", label="خط تولید B",      icon="2️⃣"),
        Department(id="quality",         module_id="production", label="کنترل کیفیت",     icon="✅"),
        # finance
        Department(id="accounting",      module_id="finance",    label="حسابداری",        icon="📒"),
        Department(id="budget",          module_id="finance",    label="بودجه‌ریزی",       icon="📊"),
        Department(id="procurement",     module_id="finance",    label="تدارکات",          icon="🛒"),
        # hr
        Department(id="personnel",       module_id="hr",         label="پرسنلی",          icon="👤"),
        Department(id="payroll",         module_id="hr",         label="حقوق",            icon="💵"),
        Department(id="training",        module_id="hr",         label="آموزش",           icon="📚"),
    ]
    for d in departments:
        if not db.query(Department).filter_by(id=d.id).first():
            db.add(d)

    db.commit()

    # ─── کاربران ───
    users_data = [
        dict(name="علی احمدی",   username="ali.ahmadi",   password="Ali@1234",    avatar="👑", department="IT",       title="مدیر سیستم", is_admin=True),
        dict(name="مریم کریمی",  username="m.karimi",     password="Maryam@456",  avatar="👩‍💼", department="مدیریت",    title="مدیرعامل"),
        dict(name="رضا محمدی",   username="r.mohammadi",  password="Reza@789",    avatar="🔧", department="تعمیرات",   title="سرپرست تعمیرات"),
        dict(name="سارا حسینی",  username="s.hosseini",   password="Sara@321",    avatar="📦", department="انبارداری", title="مسئول انبار"),
        dict(name="امیر رضایی",  username="a.rezaei",     password="Amir@654",    avatar="📊", department="مالی",      title="حسابدار ارشد"),
        dict(name="نرگس صادقی",  username="n.sadeghi",    password="Narges@111",  avatar="⚡", department="برق",       title="کارشناس برق"),
        dict(name="حسین تهرانی", username="h.tehrani",    password="Hosein@222",  avatar="🏭", department="تولید",     title="مدیر تولید"),
    ]

    created_users = {}
    for ud in users_data:
        if not db.query(User).filter_by(username=ud["username"]).first():
            u = User(
                name=ud["name"], username=ud["username"],
                hashed_password=pwd.hash(ud["password"]),
                avatar=ud["avatar"], department=ud["department"],
                title=ud["title"], is_admin=ud.get("is_admin", False)
            )
            db.add(u); db.flush()
            created_users[ud["username"]] = u.id

    db.commit()

    # ─── دسترسی‌ها ───
    ALL_OPS = ["view", "report", "chart", "export", "analysis"]

    def add_perm(username, module_id, department_id, ops):
        uid = created_users.get(username)
        if not uid: return
        existing = db.query(Permission).filter_by(
            user_id=uid, module_id=module_id, department_id=department_id
        ).first()
        if not existing:
            db.add(Permission(user_id=uid, module_id=module_id,
                              department_id=department_id, operations=ops))

    # علی احمدی — ادمین کامل
    for mod in ["workorder","warehouse","production","finance","hr"]:
        add_perm("ali.ahmadi", mod, "*", ALL_OPS)

    # مریم کریمی — مدیرعامل
    for mod in ["workorder","production","finance"]:
        add_perm("m.karimi", mod, "*", ["view","report","chart","analysis"])
    add_perm("m.karimi","warehouse","*",["view","report","chart"])
    add_perm("m.karimi","hr","personnel",["view","report"])
    add_perm("m.karimi","hr","training",["view"])

    # رضا محمدی — سرپرست تعمیرات
    add_perm("r.mohammadi","workorder","mechanical",["view","report","chart","export"])
    add_perm("r.mohammadi","workorder","electrical",["view","report","chart"])
    add_perm("r.mohammadi","warehouse","spare_parts",["view","report","export"])
    add_perm("r.mohammadi","warehouse","tools",["view","report"])

    # سارا حسینی — انبار
    add_perm("s.hosseini","warehouse","*",["view","report","chart","export"])
    add_perm("s.hosseini","production","line_a",["view"])
    add_perm("s.hosseini","production","line_b",["view"])
    add_perm("s.hosseini","finance","procurement",["view"])

    # امیر رضایی — مالی
    add_perm("a.rezaei","workorder","*",["view"])
    add_perm("a.rezaei","warehouse","main_store",["view","report"])
    add_perm("a.rezaei","finance","*",ALL_OPS)
    add_perm("a.rezaei","hr","payroll",["view","report","export"])

    # نرگس صادقی — برق
    add_perm("n.sadeghi","workorder","electrical",["view","report","chart"])
    add_perm("n.sadeghi","warehouse","main_store",["view"])
    add_perm("n.sadeghi","warehouse","tools",["view"])

    # حسین تهرانی — تولید
    add_perm("h.tehrani","workorder","*",["view","report"])
    add_perm("h.tehrani","warehouse","main_store",["view","report","export"])
    add_perm("h.tehrani","warehouse","spare_parts",["view","report"])
    add_perm("h.tehrani","warehouse","tools",["view"])
    add_perm("h.tehrani","production","*",ALL_OPS)
    add_perm("h.tehrani","finance","budget",["view"])

    db.commit()
    db.close()
    print("✅ دیتابیس با موفقیت seed شد")

if __name__ == "__main__":
    seed()
