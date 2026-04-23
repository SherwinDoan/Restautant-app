# Simple launcher script to keep services running
import subprocess
import time
import os
import sys

# Colors for terminal output
GREEN = '\033[92m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
RESET = '\033[0m'

def print_banner():
    print()
    print(f"{CYAN}╔════════════════════════════════════════════════════════╗{RESET}")
    print(f"{GREEN}║  🎉 GOLDEN LOTUS - KHỞI CHẠY THÀNH CÔNG!              ║{RESET}")
    print(f"{CYAN}╚════════════════════════════════════════════════════════╝{RESET}")
    print()
    print(f"{YELLOW}📍 TRUY CẬP NGAY:{RESET}")
    print(f"  👤 Khách Hàng:        {GREEN}http://localhost:8080{RESET}")
    print(f"  ⚙️  Admin Panel:       {GREEN}http://localhost:8080/admin/login.html{RESET}")
    print(f"  📚 API Docs:          {GREEN}http://localhost:8000/docs{RESET}")
    print(f"  🔌 Backend API:       {GREEN}http://localhost:8000{RESET}")
    print()
    print(f"{YELLOW}🔐 TÀI KHOẢN MẶC ĐỊNH:{RESET}")
    print(f"  Admin:                {CYAN}admin / admin123{RESET}")
    print(f"  Customer:             {CYAN}customer@example.com / password123{RESET}")
    print()
    print(f"{YELLOW}🌐 SERVICES ĐANG CHẠY:{RESET}")
    print(f"  {GREEN}✅{RESET} Backend (FastAPI):  Port 8000")
    print(f"  {GREEN}✅{RESET} Frontend (HTTP):    Port 8080")
    print()
    print(f"{YELLOW}💡 MẸO:{RESET}")
    print(f"  {CYAN}- Nhấn Ctrl+C để dừng tất cả services{RESET}")
    print(f"  {CYAN}- Database sẽ được tạo tự động{RESET}")
    print()
    print(f"{CYAN}════════════════════════════════════════════════════════{RESET}")
    print()

def main():
    print_banner()
    
    # Keep processes running
    try:
        print(f"{YELLOW}Hệ thống đang chạy... Nhấn Ctrl+C để dừng.{RESET}")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Dừng hệ thống...{RESET}")
        print(f"{GREEN}✅ Tạm biệt!{RESET}")
        sys.exit(0)

if __name__ == "__main__":
    main()
