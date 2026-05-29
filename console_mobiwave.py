# -*- coding: utf-8 -*-
"""
Консольное приложение MobiWave.
Работает через REST API WSGI-приложения (app.py).
"""

try:
    import requests as _req
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False


# ============================================================
# API-клиент
# ============================================================

class ApiClient:
    def __init__(self, base_url="http://127.0.0.1:5000"):
        if not _HAS_REQUESTS:
            raise RuntimeError("Установите requests: pip install requests")
        self.base_url = base_url.rstrip("/")
        self._session = _req.Session()

    def _url(self, path):
        return f"{self.base_url}{path}"

    def _handle(self, r):
        try:
            return r.json()
        except Exception:
            if r.status_code == 401:
                return {"ok": False, "message": "Не авторизован (войдите снова)"}
            if r.status_code == 403:
                return {"ok": False, "message": "Нет доступа"}
            return {"ok": False, "message": f"Сервер вернул код {r.status_code}"}

    def _get(self, path):
        try:
            return self._handle(self._session.get(self._url(path), timeout=5))
        except _req.ConnectionError:
            return {"ok": False, "message": "Нет соединения. Запущен ли app.py?"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    def _post(self, path, json=None):
        try:
            return self._handle(self._session.post(self._url(path), json=json or {}, timeout=5))
        except _req.ConnectionError:
            return {"ok": False, "message": "Нет соединения. Запущен ли app.py?"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    def _patch(self, path, json=None):
        try:
            return self._handle(self._session.patch(self._url(path), json=json or {}, timeout=5))
        except _req.ConnectionError:
            return {"ok": False, "message": "Нет соединения. Запущен ли app.py?"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    # Auth
    def login(self, phone, password):
        return self._post("/api/login", {"phone": phone, "password": password})

    def logout(self):
        return self._post("/api/logout")

    def register(self, **kwargs):
        return self._post("/api/register", kwargs)

    # Profile
    def get_profile(self):
        return self._get("/api/profile")

    def update_profile(self, **kwargs):
        return self._patch("/api/profile", kwargs)

    # Tariffs
    def get_tariffs(self):
        return self._get("/api/tariffs")

    def get_my_tariff(self):
        return self._get("/api/tariff")

    def change_tariff(self, tariff):
        return self._post("/api/tariff", {"tariff": tariff})

    # Services
    def get_services(self):
        return self._get("/api/services")

    def get_my_services(self):
        return self._get("/api/services/my")

    def toggle_service(self, service, action):
        return self._post("/api/services/toggle", {"service": service, "action": action})

    # Payments
    def get_payments(self):
        return self._get("/api/payments")

    def make_payment(self, amount, method="СБП"):
        return self._post("/api/payments", {"amount": amount, "method": method})

    # Reviews
    def get_reviews(self):
        return self._get("/api/reviews")

    def add_review(self, text, rating):
        return self._post("/api/reviews", {"text": text, "rating": rating})


# ============================================================
# Основной класс
# ============================================================

class App:
    def __init__(self, api_url="http://127.0.0.1:5000"):
        if not _HAS_REQUESTS:
            print("⚠️  Установите requests: pip install requests")
            raise SystemExit(1)
        self.api = ApiClient(api_url)
        self.current_user = None

    # ----------------------------------------------------------
    # Авторизация
    # ----------------------------------------------------------

    def do_login(self):
        print("\n=== ВХОД ===")
        phone    = input("Телефон: ").strip()
        password = input("Пароль: ")
        resp = self.api.login(phone, password)
        if resp.get("ok"):
            pr = self.api.get_profile()
            if pr.get("ok"):
                self.current_user = pr["user"]
            print(f"✅ {resp['message']}")
            return True
        print(f"❌ {resp.get('message')}")
        return False

    def do_logout(self):
        self.api.logout()
        self.current_user = None
        print("Вы вышли из аккаунта")

    def do_register(self):
        print("\n=== РЕГИСТРАЦИЯ ===")
        first_name = input("Имя: ").strip()
        last_name  = input("Фамилия: ").strip()
        phone      = input("Телефон: ").strip()
        email      = input("Email: ").strip()
        password   = input("Пароль: ")
        confirm    = input("Повторите пароль: ")
        resp = self.api.register(
            first_name=first_name, last_name=last_name,
            phone=phone, email=email,
            password=password, confirm=confirm
        )
        if resp.get("ok"):
            print(f"✅ Регистрация успешна! ID: {resp['user_id']}")
        else:
            print(f"❌ {resp.get('message')}")

    # ----------------------------------------------------------
    # Профиль
    # ----------------------------------------------------------

    def show_profile(self):
        resp = self.api.get_profile()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        u = resp["user"]
        print(f"\n=== МОЙ ПРОФИЛЬ ===")
        print(f"  Имя:     {u.get('first_name')} {u.get('last_name')}")
        print(f"  Телефон: {u.get('phone')}")
        print(f"  Email:   {u.get('email')}")
        print(f"  Тариф:   {u.get('tariff')}")
        print(f"  Баланс:  {u.get('balance')} ₽")

    def edit_profile(self):
        print("\n=== РЕДАКТИРОВАНИЕ ПРОФИЛЯ ===")
        print("(оставьте поле пустым, чтобы не менять)")

        resp = self.api.get_profile()
        u = resp.get("user", {}) if resp.get("ok") else {}

        fields = {}
        for key, label, current in [
            ("first_name",       "Имя",       u.get("first_name", "")),
            ("last_name",        "Фамилия",   u.get("last_name", "")),
            ("phone",            "Телефон",   u.get("phone", "")),
            ("email",            "Email",     u.get("email", "")),
        ]:
            val = input(f"  {label} [{current}]: ").strip()
            if val:
                fields[key] = val
            else:
                fields[key] = current

        new_pass = input("  Новый пароль (Enter — пропустить): ")
        if new_pass:
            confirm = input("  Повторите пароль: ")
            fields["new_password"]     = new_pass
            fields["confirm_password"] = confirm

        resp = self.api.update_profile(**fields)
        if resp.get("ok"):
            print("✅ Профиль обновлён!")
            pr = self.api.get_profile()
            if pr.get("ok"):
                self.current_user = pr["user"]
        else:
            print(f"❌ {resp.get('message')}")

    # ----------------------------------------------------------
    # Тарифы
    # ----------------------------------------------------------

    def show_tariffs(self):
        resp = self.api.get_tariffs()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        print("\n=== ТАРИФЫ ===")
        for t in resp["tariffs"]:
            mark = " ★" if t.get("featured") else ""
            print(f"\n  {t['name']}{mark} — {t['price']} ₽/мес")
            print(f"    {t['gb']}, {t['minutes']}, {t['sms']}")
            print(f"    {t['extra']}")

    def show_my_tariff(self):
        resp = self.api.get_my_tariff()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        d = resp["details"]
        print(f"\n=== МОЙ ТАРИФ: {resp['tariff']} ===")
        print(f"  Цена:     {d['price']} ₽/мес")
        print(f"  Интернет: {d['gb']} ГБ")
        print(f"  Минуты:   {d['min']} мин")
        print(f"  SMS:      {d['sms']}")
        print(f"  Баланс:   {resp['balance']} ₽")

    def change_tariff(self):
        self.show_tariffs()
        print("\nДоступные тарифы: Старт, Оптиум, Максимум")
        tariff = input("Введите название тарифа: ").strip()
        resp = self.api.change_tariff(tariff)
        if resp.get("ok"):
            print(f"✅ {resp['message']}")
            pr = self.api.get_profile()
            if pr.get("ok"):
                self.current_user = pr["user"]
        else:
            print(f"❌ {resp.get('message')}")

    # ----------------------------------------------------------
    # Услуги
    # ----------------------------------------------------------

    def show_services(self):
        resp     = self.api.get_services()
        my_resp  = self.api.get_my_services()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        active = my_resp.get("active_services", []) if my_resp.get("ok") else []
        print("\n=== УСЛУГИ ===")
        for i, s in enumerate(resp["services"], 1):
            status = " ✓ (подключена)" if s["title"] in active else ""
            print(f"  {i}. {s['title']} — {s['price']}{status}")
            print(f"     {s['desc']}")

    def toggle_service(self):
        resp = self.api.get_services()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        services = resp["services"]
        my_resp  = self.api.get_my_services()
        active   = my_resp.get("active_services", []) if my_resp.get("ok") else []

        print("\n=== УПРАВЛЕНИЕ УСЛУГАМИ ===")
        for i, s in enumerate(services, 1):
            status = " ✓" if s["title"] in active else ""
            print(f"  {i}. {s['title']} — {s['price']}{status}")

        try:
            idx = int(input("\nНомер услуги (0 — выход): ")) - 1
        except ValueError:
            return
        if idx == -1 or idx < 0 or idx >= len(services):
            return

        service = services[idx]["title"]
        if service in active:
            action = "disconnect"
            confirm = input(f"Отключить «{service}»? (да/нет): ").strip().lower()
        else:
            action = "connect"
            confirm = input(f"Подключить «{service}»? (да/нет): ").strip().lower()

        if confirm != "да":
            print("Отменено")
            return

        r = self.api.toggle_service(service, action)
        if r.get("ok"):
            print(f"✅ {r['message']}")
        else:
            print(f"❌ {r.get('message')}")

    # ----------------------------------------------------------
    # Платежи
    # ----------------------------------------------------------

    def show_payments(self):
        resp = self.api.get_payments()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        payments = resp["payments"]
        if not payments:
            print("История платежей пуста")
            return
        print(f"\n=== ИСТОРИЯ ПЛАТЕЖЕЙ ===")
        for p in payments:
            status = "✓" if p["status"] == "confirmed" else "⏳"
            print(f"  {status} {p['date']}  |  {p['amount']} ₽  |  {p['method']}  |  #{p['id']}")

    def make_payment(self):
        print("\n=== ПОПОЛНЕНИЕ СЧЁТА ===")
        print("Способы оплаты: СБП, Карта, Наличные")
        try:
            amount = int(input("Сумма (₽): "))
            if amount <= 0:
                print("Сумма должна быть больше нуля")
                return
        except ValueError:
            print("Введите число")
            return
        method = input("Способ оплаты [СБП]: ").strip() or "СБП"
        resp = self.api.make_payment(amount, method)
        if resp.get("ok"):
            print(f"✅ {resp['message']} (ID: {resp['payment_id']})")
            print("  Платёж будет подтверждён автоматически через несколько секунд")
        else:
            print(f"❌ {resp.get('message')}")

    # ----------------------------------------------------------
    # Отзывы
    # ----------------------------------------------------------

    def show_reviews(self):
        resp = self.api.get_reviews()
        if not resp.get("ok"):
            print(f"❌ {resp.get('message')}")
            return
        print(f"\n=== ОТЗЫВЫ ({len(resp['reviews'])}) ===")
        for r in resp["reviews"]:
            stars = "★" * r["rating"] + "☆" * (5 - r["rating"])
            print(f"\n  {r['name']}  {stars}")
            print(f"  {r['text'][:120]}{'...' if len(r['text']) > 120 else ''}")

    def add_review(self):
        print("\n=== ОСТАВИТЬ ОТЗЫВ ===")
        text = input("Текст отзыва: ").strip()
        if not text:
            print("Отзыв не может быть пустым")
            return
        try:
            rating = int(input("Оценка (1–5): "))
        except ValueError:
            print("Введите число от 1 до 5")
            return
        resp = self.api.add_review(text, rating)
        if resp.get("ok"):
            print(f"✅ {resp['message']}")
        else:
            print(f"❌ {resp.get('message')}")

    # ----------------------------------------------------------
    # Главное меню
    # ----------------------------------------------------------

    def main_menu(self):
        print("\n" + "=" * 52)
        print("   MOBIWAVE  —  консольный клиент")
        print("   Источник данных: API на http://127.0.0.1:5000")
        print("=" * 52)

        while True:
            if self.current_user:
                name    = f"{self.current_user.get('first_name', '')} {self.current_user.get('last_name', '')}".strip()
                tariff  = self.current_user.get('tariff', '')
                balance = self.current_user.get('balance', 0)
                print(f"\n[ {name} | {tariff} | {balance} ₽ ]")
                print("  1.  Мой профиль")
                print("  2.  Редактировать профиль")
                print("  3.  Мой тариф")
                print("  4.  Сменить тариф")
                print("  5.  Все тарифы")
                print("  6.  Услуги")
                print("  7.  Управление услугами")
                print("  8.  История платежей")
                print("  9.  Пополнить счёт")
                print("  10. Отзывы")
                print("  11. Оставить отзыв")
                print("  0.  Выйти из аккаунта")

                try:
                    choice = int(input("→ "))
                except ValueError:
                    print("Введите число")
                    continue

                actions = {
                    0:  self.do_logout,
                    1:  self.show_profile,
                    2:  self.edit_profile,
                    3:  self.show_my_tariff,
                    4:  self.change_tariff,
                    5:  self.show_tariffs,
                    6:  self.show_services,
                    7:  self.toggle_service,
                    8:  self.show_payments,
                    9:  self.make_payment,
                    10: self.show_reviews,
                    11: self.add_review,
                }
                if choice in actions:
                    actions[choice]()
                else:
                    print("Нет такого пункта")

            else:
                print("\n[ Главное меню ]")
                print("  1. Войти")
                print("  2. Зарегистрироваться")
                print("  3. Тарифы (без входа)")
                print("  4. Отзывы (без входа)")
                print("  0. Выход")

                try:
                    choice = int(input("→ "))
                except ValueError:
                    print("Введите число")
                    continue
                except KeyboardInterrupt:
                    print("\nПрограмма завершена")
                    break

                if choice == 0:
                    print("До свидания!")
                    break
                elif choice == 1:
                    self.do_login()
                elif choice == 2:
                    self.do_register()
                elif choice == 3:
                    self.show_tariffs()
                elif choice == 4:
                    self.show_reviews()
                else:
                    print("Нет такого пункта")


def main():
    app = App()
    app.main_menu()


if __name__ == "__main__":
    main()
