# UngDungBFS-Wikipedia

Ung dung minh hoa thuat toan BFS de tim duong lien ket ngan nhat giua 2 nhan vat/bai viet Wikipedia tren du lieu da crawl.

## Demo

GitHub Pages se tu build demo sau khi push len `main`:

https://pamhanh.github.io/UngDungBFS-Wikipedia/

Ban demo chay bang du lieu tinh xuat tu `wiki_graph.db`, nen co the tim duong va ve do thi ngay tren trinh duyet. Chuc nang crawl them du lieu can chay ban Flask local.

## Chay tren may

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Mo: http://localhost:5000

## Crawl them du lieu

```powershell
python crawler.py
```

Sau khi crawl, chay lai `python app.py` de dung du lieu moi.

## Cong nghe

- Python Flask
- SQLite
- HTML/CSS/JavaScript
- Vis.js de ve do thi
- GitHub Actions + GitHub Pages cho demo tinh
