import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import psutil
import time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading
import json
import os
from datetime import datetime

# 解决matplotlib中文显示问题
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']  # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号

class NetworkSpeedViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("网速查看器")
        self.root.geometry("800x600")
        
        # 初始化数据
        self.prev_net_io = psutil.net_io_counters()
        self.current_upload = 0
        self.current_download = 0
        self.speed_history = []
        self.time_history = []
        self.update_interval = 1000  # 1秒更新一次
        
        # 流量统计数据
        self.traffic_stats_file = "traffic_stats.json"
        self.traffic_stats = self.load_traffic_stats()
        
        # 创建界面布局
        self.create_widgets()
        
        # 启动实时更新线程
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        self.update_thread.start()
        
        # 定时更新折线图
        self.update_graph()
    
    def load_traffic_stats(self):
        """加载流量统计数据"""
        if os.path.exists(self.traffic_stats_file):
            try:
                with open(self.traffic_stats_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {}
    
    def save_traffic_stats(self):
        """保存流量统计数据"""
        try:
            with open(self.traffic_stats_file, 'w') as f:
                json.dump(self.traffic_stats, f, indent=4)
        except:
            pass
    
    def update_daily_traffic(self):
        """更新每日流量统计"""
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.traffic_stats:
            self.traffic_stats[today] = {"upload": 0, "download": 0}
        
        # current_upload和current_download已经是MB/s，所以直接累加（每秒的流量）
        self.traffic_stats[today]["upload"] += self.current_upload  # 每秒的流量是MB/s * 1秒 = MB
        self.traffic_stats[today]["download"] += self.current_download  # 每秒的流量是MB/s * 1秒 = MB
        self.save_traffic_stats()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=BOTH, expand=True)
        
        # 上半部分：实时网速展示
        speed_frame = ttk.LabelFrame(main_frame, text="实时网速", padding=10)
        speed_frame.pack(fill=X, pady=(0, 10))
        
        # 下载速度
        self.download_label = ttk.Label(speed_frame, text="下载速度: 0.00 MB/s", font=('Helvetica', 12))
        self.download_label.pack(anchor=W, pady=5)
        
        # 上传速度
        self.upload_label = ttk.Label(speed_frame, text="上传速度: 0.00 MB/s", font=('Helvetica', 12))
        self.upload_label.pack(anchor=W, pady=5)
        
        # 流量统计
        stats_frame = ttk.Frame(speed_frame)
        stats_frame.pack(fill=X, pady=10)
        
        ttk.Label(stats_frame, text="今日流量统计:").pack(side=LEFT, padx=(0, 10))
        self.today_upload_label = ttk.Label(stats_frame, text="上传: 0.00 MB")
        self.today_upload_label.pack(side=LEFT, padx=(0, 20))
        self.today_download_label = ttk.Label(stats_frame, text="下载: 0.00 MB")
        self.today_download_label.pack(side=LEFT)
        
        # 下半部分：折线图区域
        graph_frame = ttk.LabelFrame(main_frame, text="网速变化趋势", padding=10)
        graph_frame.pack(fill=BOTH, expand=True)
        
        # 刷新按钮
        self.refresh_btn = ttk.Button(graph_frame, text="刷新图表", command=self.refresh_graph)
        self.refresh_btn.pack(anchor=NE, pady=(0, 10))
        
        # 创建matplotlib图表
        self.fig, self.ax = plt.subplots(figsize=(7, 4))
        self.ax.set_title("网速变化趋势 (MB/s)")
        self.ax.set_xlabel("时间")
        self.ax.set_ylabel("速度")
        self.ax.grid(True)
        
        # 创建图表画布
        self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=True)
        
        # 历史流量按钮
        self.history_btn = ttk.Button(main_frame, text="查看历史流量", command=self.show_history)
        self.history_btn.pack(side=RIGHT, pady=(10, 0))
    
    def update_loop(self):
        """实时更新网速数据"""
        while True:
            current_net_io = psutil.net_io_counters()
            
            # 计算网速 (字节/秒)
            download_bytes = current_net_io.bytes_recv - self.prev_net_io.bytes_recv
            upload_bytes = current_net_io.bytes_sent - self.prev_net_io.bytes_sent
            
            # 转换为MB/s
            self.current_download = download_bytes / (1024 * 1024)  # 字节/秒 → MB/s
            self.current_upload = upload_bytes / (1024 * 1024)  # 字节/秒 → MB/s
            
            self.prev_net_io = current_net_io
            
            # 更新界面
            self.root.after(0, self.update_speed_display)
            
            # 更新每日流量统计
            self.update_daily_traffic()
            
            # 记录历史数据
            if len(self.speed_history) > 20:
                self.speed_history.pop(0)
                self.time_history.pop(0)
            
            self.speed_history.append((self.current_upload, self.current_download))
            self.time_history.append(time.strftime("%H:%M:%S"))
            
            time.sleep(1)
    
    def update_speed_display(self):
        """更新网速显示"""
        download_text = f"下载速度: {self.current_download:.2f} MB/s"
        upload_text = f"上传速度: {self.current_upload:.2f} MB/s"
        
        self.download_label.config(text=download_text)
        self.upload_label.config(text=upload_text)
        
        # 更新今日流量统计
        today = datetime.now().strftime("%Y-%m-%d")
        if today in self.traffic_stats:
            today_upload = self.traffic_stats[today]["upload"]
            today_download = self.traffic_stats[today]["download"]
            self.today_upload_label.config(text=f"上传: {today_upload:.2f} MB")
            self.today_download_label.config(text=f"下载: {today_download:.2f} MB")
    
    def update_graph(self):
        """更新折线图"""
        self.ax.clear()
        self.ax.set_title("网速变化趋势 (MB/s)")
        self.ax.set_xlabel("时间")
        self.ax.set_ylabel("速度")
        self.ax.grid(True)
        
        if self.speed_history:
            uploads = [x[0] for x in self.speed_history]
            downloads = [x[1] for x in self.speed_history]
            
            self.ax.plot(self.time_history, uploads, label='上传', color='#2ecc71')
            self.ax.plot(self.time_history, downloads, label='下载', color='#3498db')
            self.ax.legend()
            
            # 旋转x轴标签
            plt.xticks(rotation=45, ha='right')
            
        self.canvas.draw()
        
        # 继续定时更新
        self.root.after(self.update_interval, self.update_graph)
    
    def refresh_graph(self):
        """刷新折线图"""
        self.speed_history = []
        self.time_history = []
        self.update_graph()
    
    def show_history(self):
        """显示历史流量统计"""
        history_window = ttk.Toplevel(self.root)
        history_window.title("历史流量统计")
        history_window.geometry("600x400")
        
        # 创建树状视图
        columns = ("date", "upload", "download")
        tree = ttk.Treeview(history_window, columns=columns, show="headings")
        tree.heading("date", text="日期")
        tree.heading("upload", text="上传 (MB)")
        tree.heading("download", text="下载 (MB)")
        tree.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # 填充数据
        for date, stats in sorted(self.traffic_stats.items()):
            tree.insert("", "end", values=(date, f"{stats['upload']:.2f}", f"{stats['download']:.2f}"))

if __name__ == "__main__":
    root = ttkb.Window(themename="cosmo")
    app = NetworkSpeedViewer(root)
    root.mainloop()