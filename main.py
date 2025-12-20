import psutil
import time
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import json
import os
from datetime import datetime

class NetworkSpeedViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("网速查看器")
        self.root.geometry("800x600")
        
        # 初始化变量
        self.download_history = []
        self.upload_history = []
        self.timestamps = []
        self.max_points = 50  # 最大显示数据点
        self.last_net_io = psutil.net_io_counters()
        self.last_time = time.time()
        
        # 流量统计文件
        self.stats_file = "network_stats.json"
        self.load_stats()
        
        # 创建主框架
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        
        # 上半部分：实时网速显示
        self.create_speed_display()
        
        # 下半部分：折线图
        self.create_plot_area()
        
        # 启动定时更新
        self.update_speed()
        self.root.after(1000, self.update_speed)  # 每秒更新一次
    
    def create_speed_display(self):
        """创建实时网速显示区域"""
        speed_frame = ttk.Labelframe(self.main_frame, text="实时网速", padding=10)
        speed_frame.pack(fill=X, pady=5)
        
        # 下载速度
        self.download_label = ttk.Label(speed_frame, text="下载速度: 0 KB/s", font=("Arial", 14))
        self.download_label.grid(row=0, column=0, padx=20, pady=10)
        
        # 上传速度
        self.upload_label = ttk.Label(speed_frame, text="上传速度: 0 KB/s", font=("Arial", 14))
        self.upload_label.grid(row=0, column=1, padx=20, pady=10)
        
        # 今日流量统计
        self.today_download_label = ttk.Label(speed_frame, text="今日下载: 0 MB", font=("Arial", 12))
        self.today_download_label.grid(row=1, column=0, padx=20, pady=5)
        
        self.today_upload_label = ttk.Label(speed_frame, text="今日上传: 0 MB", font=("Arial", 12))
        self.today_upload_label.grid(row=1, column=1, padx=20, pady=5)
    
    def create_plot_area(self):
        """创建折线图显示区域"""
        plot_frame = ttk.Labelframe(self.main_frame, text="网速趋势", padding=10)
        plot_frame.pack(fill=BOTH, expand=YES, pady=5)
        
        # 刷新按钮
        refresh_btn = ttk.Button(plot_frame, text="刷新图表", command=self.refresh_plot, bootstyle=PRIMARY)
        refresh_btn.pack(side=TOP, anchor=NE, padx=5, pady=5)
        
        # 创建 matplotlib 图表
        self.fig, self.ax = plt.subplots(figsize=(7, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=YES)
    
    def update_speed(self):
        """更新网速数据"""
        current_net_io = psutil.net_io_counters()
        current_time = time.time()
        
        # 计算时间差
        time_diff = current_time - self.last_time
        if time_diff == 0:
            time_diff = 1
        
        # 计算速度
        download_speed = (current_net_io.bytes_recv - self.last_net_io.bytes_recv) / time_diff
        upload_speed = (current_net_io.bytes_sent - self.last_net_io.bytes_sent) / time_diff
        
        # 更新标签
        self.download_label.config(text=f"下载速度: {self.format_speed(download_speed)}")
        self.upload_label.config(text=f"上传速度: {self.format_speed(upload_speed)}")
        
        # 更新历史数据
        self.download_history.append(download_speed)
        self.upload_history.append(upload_speed)
        self.timestamps.append(time.time())
        
        # 保持数据点数量
        if len(self.download_history) > self.max_points:
            self.download_history.pop(0)
            self.upload_history.pop(0)
            self.timestamps.pop(0)
        
        # 更新折线图
        self.update_plot()
        
        # 更新今日流量统计
        self.update_today_stats()
        
        # 更新历史记录
        self.last_net_io = current_net_io
        self.last_time = current_time
        
        # 继续定时更新
        self.root.after(1000, self.update_speed)
    
    def update_plot(self):
        """更新折线图"""
        self.ax.clear()
        
        # 转换为 KB/s 用于显示
        download_data = [speed / 1024 for speed in self.download_history]
        upload_data = [speed / 1024 for speed in self.upload_history]
        
        # 绘制折线图
        self.ax.plot(range(len(download_data)), download_data, label='下载速度 (KB/s)', color='blue')
        self.ax.plot(range(len(upload_data)), upload_data, label='上传速度 (KB/s)', color='green')
        
        self.ax.set_xlabel('时间')
        self.ax.set_ylabel('速度 (KB/s)')
        self.ax.set_title('网速变化趋势')
        self.ax.legend()
        self.ax.grid(True)
        
        self.canvas.draw()
    
    def refresh_plot(self):
        """刷新折线图"""
        self.download_history.clear()
        self.upload_history.clear()
        self.timestamps.clear()
        self.update_plot()
    
    def format_speed(self, bytes_per_sec):
        """格式化速度显示"""
        if bytes_per_sec < 1024:
            return f"{bytes_per_sec:.2f} B/s"
        elif bytes_per_sec < 1024 * 1024:
            return f"{bytes_per_sec / 1024:.2f} KB/s"
        else:
            return f"{bytes_per_sec / (1024 * 1024):.2f} MB/s"
    
    def load_stats(self):
        """加载历史流量统计"""
        if os.path.exists(self.stats_file):
            with open(self.stats_file, 'r') as f:
                self.stats = json.load(f)
        else:
            self.stats = {}
    
    def save_stats(self):
        """保存流量统计"""
        with open(self.stats_file, 'w') as f:
            json.dump(self.stats, f, indent=4)
    
    def update_today_stats(self):
        """更新今日流量统计"""
        today = datetime.now().strftime("%Y-%m-%d")
        current_net_io = psutil.net_io_counters()
        
        if today not in self.stats:
            self.stats[today] = {
                "download": 0,
                "upload": 0,
                "start_download": current_net_io.bytes_recv,
                "start_upload": current_net_io.bytes_sent
            }
            today_download = 0
            today_upload = 0
        else:
            # 计算今日实际使用量
            today_download = current_net_io.bytes_recv - self.stats[today]["start_download"]
            today_upload = current_net_io.bytes_sent - self.stats[today]["start_upload"]
            self.stats[today]["download"] = today_download
            self.stats[today]["upload"] = today_upload
        
        # 更新标签
        self.today_download_label.config(text=f"今日下载: {today_download / (1024 * 1024):.2f} MB")
        self.today_upload_label.config(text=f"今日上传: {today_upload / (1024 * 1024):.2f} MB")
        
        # 保存统计
        self.save_stats()

if __name__ == "__main__":
    root = ttk.Window(themename="cosmo")
    app = NetworkSpeedViewer(root)
    root.mainloop()
