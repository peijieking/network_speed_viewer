import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import psutil
import time
import threading
import json
import os
from datetime import datetime, timedelta

# 设置 matplotlib 支持中文
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class NetworkSpeedViewer(tb.Window):
    def __init__(self):
        super().__init__(title="网速查看器", themename="cosmo")
        self.geometry("1200x800")
        
        # 初始化变量
        self.download_speed = tk.DoubleVar()
        self.upload_speed = tk.DoubleVar()
        self.download_total = tk.DoubleVar()
        self.upload_total = tk.DoubleVar()
        
        # 历史数据
        self.speed_history = []
        self.max_history_length = 100
        
        # 流量统计数据
        self.traffic_data_file = "traffic_data.json"
        self.traffic_data = self.load_traffic_data()
        
        # 初始化网络统计
        self.net_io = psutil.net_io_counters()
        self.last_time = time.time()
        self.last_recv = self.net_io.bytes_recv
        self.last_sent = self.net_io.bytes_sent
        
        # 创建界面
        self.create_widgets()
        
        # 启动实时更新
        self.update_speed()
        
    def create_widgets(self):
        # 主框架
        main_frame = tb.Frame(self)
        main_frame.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        
        # 上半部分：实时网速展示
        top_frame = tb.Labelframe(main_frame, text="实时网速", bootstyle="primary")
        top_frame.pack(fill=X, pady=(0, 10))
        
        # 网速显示网格
        speed_frame = tb.Frame(top_frame)
        speed_frame.pack(fill=X, padx=20, pady=20)
        
        # 下载速度
        tb.Label(speed_frame, text="下载速度:", font=('微软雅黑', 12)).grid(row=0, column=0, padx=10, pady=5, sticky=W)
        self.download_label = tb.Label(speed_frame, textvariable=self.download_speed, font=('微软雅黑', 14, 'bold'), bootstyle="success")
        self.download_label.grid(row=0, column=1, padx=10, pady=5, sticky=W)
        tb.Label(speed_frame, text="MB/s", font=('微软雅黑', 12)).grid(row=0, column=2, padx=5, pady=5, sticky=W)
        
        # 上传速度
        tb.Label(speed_frame, text="上传速度:", font=('微软雅黑', 12)).grid(row=1, column=0, padx=10, pady=5, sticky=W)
        self.upload_label = tb.Label(speed_frame, textvariable=self.upload_speed, font=('微软雅黑', 14, 'bold'), bootstyle="info")
        self.upload_label.grid(row=1, column=1, padx=10, pady=5, sticky=W)
        tb.Label(speed_frame, text="MB/s", font=('微软雅黑', 12)).grid(row=1, column=2, padx=5, pady=5, sticky=W)
        
        # 总流量
        tb.Label(speed_frame, text="今日下载:", font=('微软雅黑', 12)).grid(row=2, column=0, padx=10, pady=5, sticky=W)
        self.total_download_label = tb.Label(speed_frame, textvariable=self.download_total, font=('微软雅黑', 12), bootstyle="success")
        self.total_download_label.grid(row=2, column=1, padx=10, pady=5, sticky=W)
        tb.Label(speed_frame, text="MB", font=('微软雅黑', 12)).grid(row=2, column=2, padx=5, pady=5, sticky=W)
        
        tb.Label(speed_frame, text="今日上传:", font=('微软雅黑', 12)).grid(row=3, column=0, padx=10, pady=5, sticky=W)
        self.total_upload_label = tb.Label(speed_frame, textvariable=self.upload_total, font=('微软雅黑', 12), bootstyle="info")
        self.total_upload_label.grid(row=3, column=1, padx=10, pady=5, sticky=W)
        tb.Label(speed_frame, text="MB", font=('微软雅黑', 12)).grid(row=3, column=2, padx=5, pady=5, sticky=W)
        
        # 下半部分：折线图
        bottom_frame = tb.Labelframe(main_frame, text="网速趋势", bootstyle="info")
        bottom_frame.pack(fill=BOTH, expand=YES, pady=(0, 10))
        
        # 图表框架
        chart_frame = tb.Frame(bottom_frame)
        chart_frame.pack(fill=BOTH, expand=YES, padx=20, pady=20)
        
        # 刷新按钮
        self.refresh_btn = tb.Button(chart_frame, text="刷新图表", command=self.refresh_chart, bootstyle="primary-outline")
        self.refresh_btn.pack(side=RIGHT, padx=10, pady=10)
        
        # 创建图表
        self.fig, self.ax = plt.subplots(figsize=(10, 4), dpi=100)
        self.ax.set_title('网速变化趋势', fontsize=14)
        self.ax.set_xlabel('时间', fontsize=12)
        self.ax.set_ylabel('速度 (MB/s)', fontsize=12)
        self.ax.grid(True, alpha=0.3)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=YES)
        
        # 流量统计部分
        stats_frame = tb.Labelframe(main_frame, text="流量统计", bootstyle="warning")
        stats_frame.pack(fill=X, pady=(0, 10))
        
        # 统计表格
        columns = ('date', 'download', 'upload')
        self.stats_tree = ttk.Treeview(stats_frame, columns=columns, show='headings')
        self.stats_tree.heading('date', text='日期')
        self.stats_tree.heading('download', text='下载 (MB)')
        self.stats_tree.heading('upload', text='上传 (MB)')
        self.stats_tree.column('date', width=150)
        self.stats_tree.column('download', width=120)
        self.stats_tree.column('upload', width=120)
        self.stats_tree.pack(fill=BOTH, expand=YES, padx=20, pady=10)
        
        # 加载历史数据
        self.load_stats_data()
        
    def update_speed(self):
        try:
            # 获取当前网络统计
            net_io = psutil.net_io_counters()
            current_time = time.time()
            
            # 计算速度
            time_diff = current_time - self.last_time
            if time_diff > 0:
                recv_diff = net_io.bytes_recv - self.last_recv
                sent_diff = net_io.bytes_sent - self.last_sent
                
                # 转换为MB/s
                download_speed = recv_diff / (1024 * 1024) / time_diff
                upload_speed = sent_diff / (1024 * 1024) / time_diff
                
                # 更新显示
                self.download_speed.set(f"{download_speed:.2f}")
                self.upload_speed.set(f"{upload_speed:.2f}")
                
                # 添加到历史记录
                self.speed_history.append((current_time, download_speed, upload_speed))
                if len(self.speed_history) > self.max_history_length:
                    self.speed_history.pop(0)
                
                # 更新图表
                self.update_chart()
                
                # 更新总流量
                self.update_total_traffic()
                
                # 更新上次数据
                self.last_time = current_time
                self.last_recv = net_io.bytes_recv
                self.last_sent = net_io.bytes_sent
                
        except Exception as e:
            print(f"更新速度时出错: {e}")
            
        # 继续更新
        self.after(1000, self.update_speed)
        
    def update_chart(self):
        if len(self.speed_history) < 2:
            return
            
        # 准备数据
        times = [item[0] for item in self.speed_history]
        download_speeds = [item[1] for item in self.speed_history]
        upload_speeds = [item[2] for item in self.speed_history]
        
        # 转换时间格式
        time_labels = [datetime.fromtimestamp(t).strftime('%H:%M:%S') for t in times]
        
        # 清除旧图表
        self.ax.clear()
        
        # 绘制折线图
        self.ax.plot(time_labels, download_speeds, label='下载速度', color='#28a745', linewidth=2)
        self.ax.plot(time_labels, upload_speeds, label='上传速度', color='#17a2b8', linewidth=2)
        
        # 设置图表属性
        self.ax.set_title('网速变化趋势', fontsize=14)
        self.ax.set_xlabel('时间', fontsize=12)
        self.ax.set_ylabel('速度 (MB/s)', fontsize=12)
        self.ax.grid(True, alpha=0.3)
        self.ax.legend()
        
        # 旋转x轴标签
        plt.setp(self.ax.get_xticklabels(), rotation=45, ha='right')
        
        # 调整布局
        self.fig.tight_layout()
        
        # 更新图表
        self.canvas.draw()
        
    def refresh_chart(self):
        # 清除历史数据
        self.speed_history = []
        # 重新绘制图表
        self.update_chart()
        
    def update_total_traffic(self):
        # 获取今日日期
        today = datetime.now().strftime('%Y-%m-%d')
        
        # 获取当前流量
        net_io = psutil.net_io_counters()
        total_recv = net_io.bytes_recv / (1024 * 1024)
        total_sent = net_io.bytes_sent / (1024 * 1024)
        
        # 更新显示
        self.download_total.set(f"{total_recv:.2f}")
        self.upload_total.set(f"{total_sent:.2f}")
        
        # 更新流量统计数据
        if today in self.traffic_data:
            self.traffic_data[today]['download'] = total_recv
            self.traffic_data[today]['upload'] = total_sent
        else:
            self.traffic_data[today] = {
                'download': total_recv,
                'upload': total_sent
            }
            
        # 保存数据
        self.save_traffic_data()
        # 更新统计表格
        self.load_stats_data()
        
    def load_traffic_data(self):
        if os.path.exists(self.traffic_data_file):
            try:
                with open(self.traffic_data_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
        
    def save_traffic_data(self):
        try:
            with open(self.traffic_data_file, 'w') as f:
                json.dump(self.traffic_data, f, indent=4)
        except Exception as e:
            print(f"保存流量数据时出错: {e}")
            
    def load_stats_data(self):
        # 清空表格
        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)
            
        # 按日期排序
        sorted_dates = sorted(self.traffic_data.keys())
        
        # 填充数据
        for date in sorted_dates:
            data = self.traffic_data[date]
            self.stats_tree.insert('', 'end', values=(date, f"{data['download']:.2f}", f"{data['upload']:.2f}"))
            
if __name__ == "__main__":
    app = NetworkSpeedViewer()
    app.mainloop()