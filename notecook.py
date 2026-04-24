import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import shutil
from PIL import Image, ImageTk, ImageDraw, ImageFilter
import uuid

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(BASE_DIR, "receitas.json")
PHOTOS_DIR = os.path.join(BASE_DIR, "fotos_receitas")
os.makedirs(PHOTOS_DIR, exist_ok=True)

# ── Palette ────────────────────────────────────────────────────────────────────
BG        = "#FFD2B5"   # fundo geral (sunset claro)
CARD_BG   = "#FFFFFF"   # cards limpos

ACCENT    = "#ED6224"   # terracota (principal)
ACCENT2   = "#AE431E"   # chile rojo (hover / ativo)

ACCENT_SOFT = "#EAC891" # sunset (detalhes leves)

TEXT      = "#2D1E16"   # texto principal (marrom escuro)
TEXT_DIM  = "#7A5C4D"   # texto secundário

ENTRY_BG  = "#F8EFE5"   # campos input suaves
ENTRY_FG  = "#2D1E16"

BORDER    = "#E0C3A3"   # bordas suaves

SUCCESS   = "#8A9A5B"   # olive (perfeito pra “ok”)
DANGER    = "#C0392B"

FONT_TITLE  = ("Georgia", 22, "bold")
FONT_SECT   = ("Georgia", 14, "bold")
FONT_LABEL  = ("Helvetica", 10, "bold")
FONT_BODY   = ("Helvetica", 10)
FONT_SMALL  = ("Helvetica", 9)
FONT_CARD   = ("Georgia", 12, "bold")
FONT_BTN    = ("Helvetica", 10, "bold")

# ── Data helpers ───────────────────────────────────────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_data(recipes):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(recipes, f, ensure_ascii=False, indent=2)

# ── Round image helper ─────────────────────────────────────────────────────────
def make_round_image(path, size=(160, 160)):
    try:
        img = Image.open(path).convert("RGBA")
        img = img.resize(size, Image.LANCZOS)
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle([0, 0, size[0]-1, size[1]-1], radius=16, fill=255)
        result = Image.new("RGBA", size, (0, 0, 0, 0))
        result.paste(img, mask=mask)
        return ImageTk.PhotoImage(result)
    except Exception:
        return None

def placeholder_image(size=(160, 160)):
    img = Image.new("RGBA", size, (50, 33, 15, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, size[0]-1, size[1]-1], radius=16, fill=(50, 33, 15, 255), outline=(74, 50, 24, 255), width=2)
    # fork & knife icon (simplified lines)
    cx, cy = size[0]//2, size[1]//2
    draw.line([(cx-18, cy-28), (cx-18, cy+28)], fill=(100, 68, 35), width=3)
    draw.line([(cx-24, cy-28), (cx-24, cy-8)], fill=(100, 68, 35), width=3)
    draw.line([(cx-12, cy-28), (cx-12, cy-8)], fill=(100, 68, 35), width=3)
    draw.line([(cx-18, cy-8), (cx-18, cy+10)], fill=(100, 68, 35), width=3)
    draw.line([(cx+18, cy-28), (cx+18, cy+28)], fill=(100, 68, 35), width=3)
    draw.line([(cx+12, cy-28), (cx+24, cy-10)], fill=(100, 68, 35), width=3)
    draw.line([(cx+24, cy-10), (cx+18, cy)], fill=(100, 68, 35), width=3)
    return ImageTk.PhotoImage(img)

# ══════════════════════════════════════════════════════════════════════════════
class RecipeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🍳 Livro de Receitas")
        self.geometry("1280x720")
        self.minsize(900, 600)
        self.configure(bg=BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar",
                        background=ENTRY_BG, troughcolor=BG,
                        arrowcolor=TEXT_DIM, bordercolor=BG,
                        darkcolor=ENTRY_BG, lightcolor=ENTRY_BG)
        self.recipes = load_data()
        self._photo_refs = []   # keep PhotoImage alive
        self._build_ui()
        self.show_list()

    # ── Layout skeleton ────────────────────────────────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=CARD_BG, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🍳  Livro de Receitas", font=FONT_TITLE,
                 bg=CARD_BG, fg=ACCENT).pack(side="left", padx=24, pady=10)
        self.btn_nova = self._accent_btn(hdr, "+ Nova Receita", self._open_form, side="right", padx=20)

        # Separator
        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x")

        # Search bar
        search_row = tk.Frame(self, bg=BG, pady=10)
        search_row.pack(fill="x", padx=24)
        tk.Label(search_row, text="🔍", bg=BG, fg=TEXT_DIM, font=("Helvetica",13)).pack(side="left")
        self.search_var = tk.StringVar(master=self)
        self.search_var.trace_add("write", lambda *_: self.show_list())
        e = tk.Entry(search_row, textvariable=self.search_var,
                     bg=ENTRY_BG, fg=ENTRY_FG, insertbackground=ACCENT,
                     relief="flat", font=FONT_BODY, bd=0)
        e.pack(side="left", fill="x", expand=True, ipady=6, padx=8)
        tk.Frame(search_row, bg=BORDER, height=1).pack(side="left", fill="y")

        # Main area (scrollable card grid  OR  detail/form)
        self.main = tk.Frame(self, bg=BG)
        self.main.pack(fill="both", expand=True, padx=0, pady=0)

    # ── Accent button helper ──────────────────────────────────────────────────
    def _accent_btn(self, parent, text, cmd, side="left", padx=4, pady=4,
                    color=ACCENT, hover=ACCENT2, fg=BG):
        btn = tk.Button(parent, text=text, command=cmd,
                        bg=color, fg=fg, activebackground=hover, activeforeground=fg,
                        font=FONT_BTN, relief="flat", bd=0,
                        padx=14, pady=6, cursor="hand2")
        btn.pack(side=side, padx=padx, pady=pady)
        return btn

    def _flat_btn(self, parent, text, cmd, color=CARD_BG, fg=TEXT,
                  side="left", padx=4, pady=4):
        btn = tk.Button(parent, text=text, command=cmd,
                        bg=color, fg=fg, activebackground=BORDER, activeforeground=TEXT,
                        font=FONT_BTN, relief="flat", bd=0,
                        padx=12, pady=6, cursor="hand2")
        btn.pack(side=side, padx=padx, pady=pady)
        return btn

    # ── Clear main ────────────────────────────────────────────────────────────
    def _clear_main(self):
        for w in self.main.winfo_children():
            w.destroy()
        self._photo_refs.clear()

    # ══════════════════════════════════════════════════════════════════════════
    # LIST VIEW
    # ══════════════════════════════════════════════════════════════════════════
    def show_list(self):
        self._clear_main()
        self.btn_nova.config(state="normal")

        query = self.search_var.get().lower()
        filtered = [r for r in self.recipes
                    if query in r["nome"].lower()
                    or query in r.get("descricao","").lower()]

        canvas = tk.Canvas(self.main, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(self.main, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        frame = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window((0,0), window=frame, anchor="nw")

        def on_resize(e):
            canvas.itemconfig(win_id, width=e.width)
        canvas.bind("<Configure>", on_resize)
        frame.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        if not filtered:
            tk.Label(frame, text="Nenhuma receita encontrada 🍽️",
                     font=FONT_SECT, bg=BG, fg=TEXT_DIM).pack(pady=80)
            return

        COLS = 3
        for i, rec in enumerate(filtered):
            row, col = divmod(i, COLS)
            self._recipe_card(frame, rec, row, col)

    def _recipe_card(self, parent, rec, row, col):
        card = tk.Frame(parent, bg=CARD_BG, cursor="hand2",
                        padx=0, pady=0)
        card.grid(row=row, column=col, padx=16, pady=16, sticky="nsew")
        parent.columnconfigure(col, weight=1)

        # Photo
        photo_frame = tk.Frame(card, bg=CARD_BG)
        photo_frame.pack(fill="x", padx=16, pady=(16,8))

        photo_path = rec.get("foto","")
        if photo_path and os.path.exists(photo_path):
            img = make_round_image(photo_path, (180, 130))
        else:
            img = None

        if img is None:
            img = self._placeholder_card()

        self._photo_refs.append(img)
        lbl_img = tk.Label(photo_frame, image=img, bg=CARD_BG)
        lbl_img.pack()

        # Name
        tk.Label(card, text=rec["nome"], font=FONT_CARD,
                 bg=CARD_BG, fg=TEXT, wraplength=220).pack(padx=16, pady=(4,2))

        # Desc
        desc = rec.get("descricao","")
        if desc:
            tk.Label(card, text=desc[:80]+("…" if len(desc)>80 else ""),
                     font=FONT_SMALL, bg=CARD_BG, fg=TEXT_DIM,
                     wraplength=220, justify="center").pack(padx=16, pady=(0,8))

        # Buttons row
        btn_row = tk.Frame(card, bg=CARD_BG)
        btn_row.pack(pady=(4,14))

        tk.Button(btn_row, text="Ver", command=lambda r=rec: self.show_detail(r),
                  bg=ACCENT, fg=BG, activebackground=ACCENT2,
                  font=FONT_BTN, relief="flat", padx=12, pady=4,
                  cursor="hand2").pack(side="left", padx=4)
        tk.Button(btn_row, text="Editar", command=lambda r=rec: self._open_form(r),
                  bg=ENTRY_BG, fg=TEXT, activebackground=BORDER,
                  font=FONT_BTN, relief="flat", padx=10, pady=4,
                  cursor="hand2").pack(side="left", padx=4)
        tk.Button(btn_row, text="✕", command=lambda r=rec: self._delete(r),
                  bg=DANGER, fg="white", activebackground="#922b21",
                  font=FONT_BTN, relief="flat", padx=8, pady=4,
                  cursor="hand2").pack(side="left", padx=4)

        # Hover effect
        def on_enter(_):  card.configure(bg="#EDE1D3"); _refresh_bg(card, "#EDE1D3")
        def on_leave(_):  card.configure(bg=CARD_BG);   _refresh_bg(card, CARD_BG)

        def _refresh_bg(w, c):
            for child in w.winfo_children():
                try: child.configure(bg=c)
                except: pass

        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)

    def _placeholder_card(self):
        return placeholder_image((180, 130))

    # ══════════════════════════════════════════════════════════════════════════
    # DETAIL VIEW
    # ══════════════════════════════════════════════════════════════════════════
    def show_detail(self, rec):
        self._clear_main()

        canvas = tk.Canvas(self.main, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(self.main, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        frame = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window((0,0), window=frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # Back button
        btn_row = tk.Frame(frame, bg=BG)
        btn_row.pack(fill="x", padx=28, pady=(20,0))
        tk.Button(btn_row, text="← Voltar", command=self.show_list,
                  bg=ENTRY_BG, fg=TEXT, activebackground=BORDER,
                  font=FONT_BTN, relief="flat", padx=12, pady=5,
                  cursor="hand2").pack(side="left")
        tk.Button(btn_row, text="✏ Editar", command=lambda: self._open_form(rec),
                  bg=ACCENT, fg=BG, activebackground=ACCENT2,
                  font=FONT_BTN, relief="flat", padx=12, pady=5,
                  cursor="hand2").pack(side="left", padx=8)

        # Header card
        hcard = tk.Frame(frame, bg=CARD_BG)
        hcard.pack(fill="x", padx=28, pady=20)

        inner = tk.Frame(hcard, bg=CARD_BG)
        inner.pack(fill="x", padx=24, pady=24)

        # Photo
        photo_path = rec.get("foto","")
        if photo_path and os.path.exists(photo_path):
            img = make_round_image(photo_path, (220, 180))
        else:
            img = placeholder_image((220, 180))
        self._photo_refs.append(img)
        tk.Label(inner, image=img, bg=CARD_BG).pack(side="left", padx=(0,24))

        info = tk.Frame(inner, bg=CARD_BG)
        info.pack(side="left", fill="both", expand=True)

        tk.Label(info, text=rec["nome"], font=("Georgia", 20, "bold"),
                 bg=CARD_BG, fg=TEXT, anchor="w").pack(fill="x")
        tk.Frame(info, bg=ACCENT, height=2).pack(fill="x", pady=8)

        desc = rec.get("descricao","")
        if desc:
            tk.Label(info, text=desc, font=FONT_BODY, bg=CARD_BG, fg=TEXT_DIM,
                     wraplength=480, justify="left", anchor="w").pack(fill="x")

        # Ingredients & Prep
        body = tk.Frame(frame, bg=BG)
        body.pack(fill="x", padx=28, pady=(0,28))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)

        # Ingredients
        ing_card = tk.Frame(body, bg=CARD_BG)
        ing_card.grid(row=0, column=0, sticky="nsew", padx=(0,12))
        tk.Label(ing_card, text="🥕  Ingredientes", font=FONT_SECT,
                 bg=CARD_BG, fg=ACCENT).pack(anchor="w", padx=16, pady=(14,6))
        tk.Frame(ing_card, bg=BORDER, height=1).pack(fill="x", padx=16)
        ings = rec.get("ingredientes","").strip()
        tk.Label(ing_card, text=ings if ings else "—",
                 font=FONT_BODY, bg=CARD_BG, fg=TEXT,
                 wraplength=300, justify="left", anchor="w").pack(
                 padx=16, pady=12, fill="x")

        # Preparation
        prep_card = tk.Frame(body, bg=CARD_BG)
        prep_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(prep_card, text="👨‍🍳  Modo de Preparo", font=FONT_SECT,
                 bg=CARD_BG, fg=ACCENT).pack(anchor="w", padx=16, pady=(14,6))
        tk.Frame(prep_card, bg=BORDER, height=1).pack(fill="x", padx=16)
        prep = rec.get("modo_preparo","").strip()
        tk.Label(prep_card, text=prep if prep else "—",
                 font=FONT_BODY, bg=CARD_BG, fg=TEXT,
                 wraplength=500, justify="left", anchor="w").pack(
                 padx=16, pady=12, fill="x")

    # ══════════════════════════════════════════════════════════════════════════
    # FORM (create / edit)
    # ══════════════════════════════════════════════════════════════════════════
    def _open_form(self, rec=None):
        self._clear_main()
        self.btn_nova.config(state="disabled")

        editing = rec is not None
        self._form_photo_path = rec["foto"] if editing and rec.get("foto") else ""

        canvas = tk.Canvas(self.main, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(self.main, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        frame = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window((0,0), window=frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # Title
        title_txt = "✏️  Editar Receita" if editing else "✨  Nova Receita"
        tk.Label(frame, text=title_txt, font=("Georgia", 18, "bold"),
                 bg=BG, fg=ACCENT).pack(anchor="w", padx=32, pady=(24,4))
        tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", padx=32, pady=(0,20))

        content = tk.Frame(frame, bg=BG)
        content.pack(fill="x", padx=32)
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)

        # LEFT column
        left = tk.Frame(content, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0,16))

        # Name
        self._field_label(left, "Nome da Receita *")
        self.var_nome = tk.StringVar(master=self, value=rec["nome"] if editing else "")
        self._entry(left, self.var_nome)

        # Description
        self._field_label(left, "Descrição")
        self.var_desc = tk.StringVar(master=self, value=rec.get("descricao","") if editing else "")
        self._entry(left, self.var_desc)

        # Photo
        self._field_label(left, "Foto da Receita")
        photo_frame = tk.Frame(left, bg=BG)
        photo_frame.pack(fill="x", pady=(0,12))

        self.lbl_photo = tk.Label(photo_frame, bg=ENTRY_BG, fg=TEXT_DIM,
                                  text="Nenhuma foto selecionada",
                                  font=FONT_SMALL, relief="flat",
                                  padx=10, pady=6, anchor="w")
        self.lbl_photo.pack(side="left", fill="x", expand=True)

        self._photo_thumb_lbl = tk.Label(photo_frame, bg=BG)
        self._photo_thumb_lbl.pack(side="left", padx=(8,0))

        tk.Button(photo_frame, text="📷 Escolher Foto",
                  command=self._pick_photo,
                  bg=ACCENT, fg=BG, activebackground=ACCENT2,
                  font=FONT_BTN, relief="flat", padx=10, pady=5,
                  cursor="hand2").pack(side="left", padx=(8,0))

        if editing and rec.get("foto") and os.path.exists(rec["foto"]):
            self._show_thumb(rec["foto"])
            self.lbl_photo.config(text=os.path.basename(rec["foto"]))

        # RIGHT column
        right = tk.Frame(content, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")

        # Ingredients
        self._field_label(right, "Ingredientes *")
        tk.Label(right, text="(um por linha)", font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(anchor="w")
        self.txt_ing = self._text_area(right, 8)
        if editing:
            self.txt_ing.insert("1.0", rec.get("ingredientes",""))

        # Preparation
        self._field_label(right, "Modo de Preparo *")
        self.txt_prep = self._text_area(right, 10)
        if editing:
            self.txt_prep.insert("1.0", rec.get("modo_preparo",""))

        # Buttons
        tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", padx=32, pady=(20,12))
        btn_row = tk.Frame(frame, bg=BG)
        btn_row.pack(pady=(0,32))

        lbl_save = "💾 Salvar Alterações" if editing else "✅ Criar Receita"
        tk.Button(btn_row, text=lbl_save,
                  command=lambda: self._save(rec),
                  bg=SUCCESS, fg="white", activebackground="#639937",
                  font=FONT_BTN, relief="flat", padx=18, pady=8,
                  cursor="hand2").pack(side="left", padx=8)
        tk.Button(btn_row, text="✕ Cancelar",
                  command=self.show_list,
                  bg=DANGER, fg="white", activebackground="#922b21",
                  font=FONT_BTN, relief="flat", padx=14, pady=8,
                  cursor="hand2").pack(side="left", padx=8)

    def _field_label(self, parent, text):
        tk.Label(parent, text=text, font=FONT_LABEL, bg=BG, fg=TEXT
                 ).pack(anchor="w", pady=(8,2))

    def _entry(self, parent, var):
        e = tk.Entry(parent, textvariable=var,
                     bg=ENTRY_BG, fg=ENTRY_FG, insertbackground=ACCENT,
                     relief="flat", font=FONT_BODY, bd=0)
        e.pack(fill="x", ipady=7, pady=(0,4))
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x")

    def _text_area(self, parent, lines):
        frame = tk.Frame(parent, bg=ENTRY_BG)
        frame.pack(fill="x", pady=(0,4))
        txt = tk.Text(frame, bg=ENTRY_BG, fg=ENTRY_FG, insertbackground=ACCENT,
                      relief="flat", font=FONT_BODY, bd=0,
                      height=lines, wrap="word",
                      selectbackground=ACCENT2)
        sb = ttk.Scrollbar(frame, command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        txt.pack(fill="both", expand=True, padx=8, pady=6)
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x")
        return txt

    def _pick_photo(self):
        path = filedialog.askopenfilename(
            title="Selecionar foto",
            filetypes=[("Imagens", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"),
                       ("Todos os arquivos", "*.*")])
        if path:
            self._form_photo_path = path
            self.lbl_photo.config(text=os.path.basename(path))
            self._show_thumb(path)

    def _show_thumb(self, path):
        try:
            img = Image.open(path).convert("RGBA")
            img.thumbnail((56, 56), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._photo_refs.append(photo)
            self._photo_thumb_lbl.config(image=photo)
        except Exception:
            pass

    # ── Save ──────────────────────────────────────────────────────────────────
    def _save(self, existing=None):
        nome = self.var_nome.get().strip()
        desc = self.var_desc.get().strip()
        ing  = self.txt_ing.get("1.0", "end").strip()
        prep = self.txt_prep.get("1.0", "end").strip()

        if not nome:
            messagebox.showerror("Erro", "O nome da receita é obrigatório.")
            return

        # Copy photo to app folder
        final_photo = ""
        if self._form_photo_path:
            # If it's already inside PHOTOS_DIR, keep it
            if os.path.dirname(os.path.abspath(self._form_photo_path)) == os.path.abspath(PHOTOS_DIR):
                final_photo = self._form_photo_path
            else:
                ext = os.path.splitext(self._form_photo_path)[1]
                dest = os.path.join(PHOTOS_DIR, str(uuid.uuid4()) + ext)
                shutil.copy2(self._form_photo_path, dest)
                final_photo = dest

        if existing:
            # Update
            existing["nome"]         = nome
            existing["descricao"]    = desc
            existing["ingredientes"] = ing
            existing["modo_preparo"] = prep
            if final_photo:
                existing["foto"] = final_photo
            save_data(self.recipes)
            messagebox.showinfo("Sucesso", f'Receita "{nome}" atualizada!')
        else:
            # Create
            new_rec = {
                "id":           str(uuid.uuid4()),
                "nome":         nome,
                "descricao":    desc,
                "ingredientes": ing,
                "modo_preparo": prep,
                "foto":         final_photo
            }
            self.recipes.append(new_rec)
            save_data(self.recipes)
            messagebox.showinfo("Sucesso", f'Receita "{nome}" criada com sucesso!')

        self.btn_nova.config(state="normal")
        self.show_list()

    # ── Delete ────────────────────────────────────────────────────────────────
    def _delete(self, rec):
        if not messagebox.askyesno("Confirmar",
                f'Excluir a receita "{rec["nome"]}"?'):
            return
        # Remove photo file if it's in our folder
        photo = rec.get("foto","")
        if photo and os.path.exists(photo) and \
           os.path.dirname(os.path.abspath(photo)) == os.path.abspath(PHOTOS_DIR):
            try: os.remove(photo)
            except: pass
        self.recipes = [r for r in self.recipes if r["id"] != rec["id"]]
        save_data(self.recipes)
        self.show_list()


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = RecipeApp()
    app.mainloop()