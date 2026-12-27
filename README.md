# คลังข่าวทำคลิป — วิธีติดตั้ง
1. สร้างรีโปใหม่บน GitHub (Public)
2. Settings → Pages → Source เลือก **GitHub Actions**
3. อัปโหลด `index.html` และ `fetch_news.py`
4. Add file → Create new file ตั้งชื่อ `.github/workflows/news.yml` แล้ววางเนื้อหาจาก `news.yml`
5. แท็บ Actions → news → Run workflow
6. เปิด `https://ชื่อผู้ใช้.github.io/ชื่อรีโป/`

## แจ้งเตือนเข้ามือถือ
1. ลงแอพ **ntfy** (Play Store / App Store)
2. กด + สมัครหัวข้อ ตั้งชื่อยาวๆ ที่เดายาก เช่น `clip-` ตามด้วยตัวอักษรสุ่ม 16 ตัว
3. ในรีโป: Settings → Secrets and variables → Actions → New repository secret ชื่อ `NTFY_TOPIC` ค่าคือชื่อหัวข้อเดียวกัน
4. Actions → news → Run workflow เพื่อทดสอบ (แจ้งเตือนเมื่อมีข่าวใหม่)
