"""停車場車牌管理系統（資料結構期末作業）
資料結構：dict（在場車輛）、deque（等候佇列）、list（出場紀錄）
"""
import math
import random
import re
import tkinter as tk
from collections import deque
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

CAPACITY = 5          # 車位數（設小一點方便 demo 等候功能）
FREE_MINUTES = 30     # 免費時間
HOURLY_RATE = 50      # 每小時費率
DAILY_MAX = 300       # 每 24 小時上限


class ParkingSystem:
    def __init__(self):
        self.parked = {}        # 車牌 -> 入場時間
        self.waiting = deque()  # 先到先進
        self.history = []       # (車牌, 入場, 出場, 金額)
        self.offset = timedelta()

    def now(self):
        return datetime.now() + self.offset

    def detect_plate(self, text):
        """整理輸入並檢查車牌格式，不合格回傳 None"""
        plate = text.strip().upper()
        ok = re.fullmatch(r"[A-Z0-9]{2,4}-[A-Z0-9]{2,4}", plate)
        return plate if ok else None

    def random_plate(self):
        """隨機產生車牌，模擬 Webcam 辨識"""
        letters = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVXYZ", k=3))
        return f"{letters}-{random.randint(1000, 9999)}"

    def is_in_lot(self, plate):
        return plate in self.parked

    def simulate_entry(self, plate):
        if self.is_in_lot(plate):
            return False, f"{plate} 已在場內，禁止重複入場"
        if plate in self.waiting:
            return False, f"{plate} 已在等候中"
        if len(self.parked) >= CAPACITY:
            self.waiting.append(plate)
            return True, f"車位已滿，{plate} 排入等候第 {len(self.waiting)} 位"
        self.parked[plate] = self.now()
        return True, f"{plate} 入場成功，柵門開啟（歡迎光臨）"

    def calculate_fee(self, start, end):
        """回傳 (停車分鐘, 金額)"""
        minutes = int((end - start).total_seconds() // 60)
        if minutes <= FREE_MINUTES:
            return minutes, 0
        days, rest = divmod(minutes, 1440)
        fee = days * DAILY_MAX + min(math.ceil(rest / 60) * HOURLY_RATE, DAILY_MAX)
        return minutes, fee

    def simulate_exit(self, plate):
        if not self.is_in_lot(plate):
            return False, f"{plate} 不在場內，禁止出場"
        start, end = self.parked.pop(plate), self.now()
        minutes, fee = self.calculate_fee(start, end)
        self.history.append((plate, start, end, fee))
        msg = (f"{plate} 出場\n停車 {minutes // 60} 小時 {minutes % 60} 分\n"
               f"應收 {fee} 元\n柵門開啟（一路順風）")
        if self.waiting:
            next_plate = self.waiting.popleft()
            self.parked[next_plate] = end
            msg += f"\n等候車 {next_plate} 自動入場"
        return True, msg


class App:
    def __init__(self, root):
        self.lot = ParkingSystem()
        root.title("停車場車牌管理系統")
        root.geometry("760x520")

        self.status = ttk.Label(root, font=("", 20, "bold"))
        self.status.pack(pady=10)

        bar = ttk.Frame(root)
        bar.pack()
        ttk.Label(bar, text="車牌").pack(side="left")
        self.entry = ttk.Entry(bar, width=14, font=("", 16))
        self.entry.pack(side="left", padx=6)
        ttk.Button(bar, text="模擬鏡頭辨識", command=self.scan).pack(side="left", padx=4)
        ttk.Button(bar, text="入場", command=lambda: self.act(self.lot.simulate_entry)).pack(side="left")
        ttk.Button(bar, text="出場", command=lambda: self.act(self.lot.simulate_exit)).pack(side="left")
        ttk.Button(bar, text="時間 +1 小時（測試）", command=self.skip).pack(side="left", padx=6)

        self.message = ttk.Label(root, text="格式範例：ABC-1234", justify="center")
        self.message.pack(pady=10)

        ttk.Label(root, text="在場車輛").pack()
        self.table = self.make_table(root, ("車牌", "入場時間"))
        self.queue_label = ttk.Label(root)
        self.queue_label.pack(pady=4)
        ttk.Label(root, text="出場紀錄").pack()
        self.log = self.make_table(root, ("車牌", "入場時間", "出場時間", "金額"))
        self.refresh()

    def make_table(self, root, columns):
        table = ttk.Treeview(root, columns=columns, show="headings", height=5)
        for c in columns:
            table.heading(c, text=c)
            table.column(c, width=150, anchor="center")
        table.pack(padx=10)
        return table

    def act(self, action):
        plate = self.lot.detect_plate(self.entry.get())
        if plate is None:
            messagebox.showwarning("格式錯誤", "請輸入像 ABC-1234 的車牌")
            return
        ok, msg = action(plate)
        self.message.config(text=msg)
        if not ok:
            messagebox.showwarning("已阻擋", msg)
        self.entry.delete(0, "end")
        self.refresh()

    def scan(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, self.lot.random_plate())

    def skip(self):
        self.lot.offset += timedelta(hours=1)
        self.message.config(text="模擬時間已前進 1 小時")

    def refresh(self):
        fmt = "%m/%d %H:%M"
        income = sum(record[3] for record in self.lot.history)
        self.status.config(
            text=f"剩餘車位 {CAPACITY - len(self.lot.parked)} / {CAPACITY}　營收 {income} 元")
        self.queue_label.config(text="等候中：" + ("、".join(self.lot.waiting) or "無"))
        self.table.delete(*self.table.get_children())
        for plate, start in self.lot.parked.items():
            self.table.insert("", "end", values=(plate, start.strftime(fmt)))
        self.log.delete(*self.log.get_children())
        for plate, start, end, fee in reversed(self.lot.history):
            self.log.insert("", "end", values=(plate, start.strftime(fmt), end.strftime(fmt), fee))


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
