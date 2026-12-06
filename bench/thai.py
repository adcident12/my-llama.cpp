"""Thai side-by-side prompts for the running profile; saves answers + server timings to results/<label>.thai.json."""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'http://127.0.0.1:11435/v1/chat/completions'
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()
H = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY}
P = [
 ('explain', 'อธิบายความแตกต่างระหว่าง TCP กับ UDP ให้นักเรียน ม.3 เข้าใจ ไม่เกิน 5 บรรทัด'),
 ('translate', 'แปลเป็นภาษาไทยที่เป็นธรรมชาติ ตอบแค่คำแปล: "The quarterly report shows revenue grew 12% while operating costs fell, but the board remains cautious about next year\'s outlook."'),
 ('math', 'ส้มกิโลกรัมละ 45 บาท ซื้อ 3.5 กิโลกรัม ได้ส่วนลด 10% ต้องจ่ายกี่บาท ตอบตัวเลขพร้อมวิธีคิดสั้น ๆ'),
 ('summary', 'สรุปข้อความนี้ใน 1 ประโยค: กรมอุตุนิยมวิทยาประกาศเตือนพายุฤดูร้อนในภาคเหนือและภาคตะวันออกเฉียงเหนือระหว่างวันที่ 12-14 นี้ จะมีฝนฟ้าคะนอง ลมกระโชกแรง และลูกเห็บตกบางแห่ง ขอให้ประชาชนหลีกเลี่ยงการอยู่ในที่โล่งแจ้งและใต้ต้นไม้ใหญ่ ส่วนเกษตรกรควรเตรียมป้องกันความเสียหายต่อพืชผล'),
 ('soc_alert', 'เขียนข้อความแจ้งเตือนความปลอดภัยภาษาไทยสั้น ๆ (ไม่เกิน 4 บรรทัด) สำหรับโพสต์ใน Discord: มีการพยายามล็อกอิน SSH ผิด 50 ครั้งจาก IP 203.0.113.7 ภายใน 5 นาที บนเซิร์ฟเวอร์ 192.168.0.50'),
]
out = []
for pid, prompt in P:
    body = {'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': 4096}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), H), timeout=900))
    m = r['choices'][0]['message']; tm = r.get('timings', {})
    row = {'id': pid, 'prompt': prompt, 'answer': (m.get('content') or '').strip(), 'reasoning_chars': len(m.get('reasoning_content') or ''),
           'completion_tokens': r['usage']['completion_tokens'], 'gen_tok_s': round(tm.get('predicted_per_second', 0), 1),
           'prompt_ms': round(tm.get('prompt_ms', 0)), 'finish': r['choices'][0]['finish_reason'], 'wall_s': round(time.time() - t, 1)}
    out.append(row); print(sys.argv[1], pid, row['completion_tokens'], 'tok', row['gen_tok_s'], 'tok/s', row['finish'], '|', row['answer'][:80].replace('\n', ' '), flush=True)
json.dump(out, open(os.path.join(HERE, 'results', f'{sys.argv[1]}.thai.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
