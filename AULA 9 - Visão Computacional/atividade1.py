import os
import tkinter as tk
from tkinter import filedialog, messagebox

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import cv2
import torch
from ultralytics import YOLO

torch.set_num_threads(1)

DEFAULT_IMAGE = "i.png"
MODEL_NAME = "yolov8n.pt"
CONF = 0.4

GRUPOS = {
    "pessoa": [0],
    "carro": [2],
    "aviao": [4],
    "animal": [14, 15, 16, 17, 18, 19, 20, 21, 22, 23],
}

CLASSES = [cls_id for ids in GRUPOS.values() for cls_id in ids]


class AppDetector:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Detector YOLO (1 CPU)")
        self.root.geometry("460x480")

        self.model = YOLO(MODEL_NAME)
        self.current_path = DEFAULT_IMAGE
        self.preview_photo = None

        self.path_var = tk.StringVar(value=self.current_path)
        self.resumo_var = tk.StringVar(value="Possui algum desses objetos: -")
        self.detalhe_vars = {
            grupo: tk.StringVar(value=f"{grupo.capitalize()}: -")
            for grupo in GRUPOS
        }

        self._build_ui()
        if os.path.exists(self.current_path):
            self.analisar_imagem(self.current_path)

    def _build_ui(self) -> None:
        topo = tk.Frame(self.root, padx=10, pady=10)
        topo.pack(fill=tk.X)

        tk.Entry(topo, textvariable=self.path_var, width=34).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(topo, text="Escolher", command=self.escolher_imagem).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(topo, text="Verificar", command=self.verificar_atual).pack(side=tk.LEFT)

        self.canvas = tk.Label(self.root, text="Sem pre-visualizacao", bg="#e5e5e5", width=48, height=14)
        self.canvas.pack(padx=10, pady=6)

        caixa_res = tk.Frame(self.root, padx=14, pady=8)
        caixa_res.pack(fill=tk.X)

        tk.Label(
            caixa_res,
            textvariable=self.resumo_var,
            font=("Arial", 11, "bold"),
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        for grupo in GRUPOS:
            tk.Label(
                caixa_res,
                textvariable=self.detalhe_vars[grupo],
                font=("Arial", 10),
                anchor="w",
            ).pack(fill=tk.X)

    def _atualizar_preview(self, bgr_img) -> None:
        h, w = bgr_img.shape[:2]
        max_w, max_h = 360, 200
        escala = min(max_w / max(w, 1), max_h / max(h, 1), 1.0)
        nw = max(1, int(w * escala))
        nh = max(1, int(h * escala))
        redimensionada = cv2.resize(bgr_img, (nw, nh))
        ok, buf = cv2.imencode(".png", redimensionada)
        if ok:
            self.preview_photo = tk.PhotoImage(data=buf.tobytes())
            self.canvas.config(image=self.preview_photo, text="", width=nw, height=nh)

    def escolher_imagem(self) -> None:
        caminho = filedialog.askopenfilename(
            title="Selecione uma imagem",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Todos", "*.*")],
        )
        if caminho:
            self.path_var.set(caminho)
            self.analisar_imagem(caminho)

    def verificar_atual(self) -> None:
        self.analisar_imagem(self.path_var.get().strip())

    def analisar_imagem(self, caminho: str) -> None:
        if not caminho or not os.path.exists(caminho):
            messagebox.showerror("Erro", f"Imagem nao encontrada:\n{caminho}")
            return

        image = cv2.imread(caminho)
        if image is None:
            messagebox.showerror("Erro", f"Nao foi possivel abrir a imagem:\n{caminho}")
            return

        self._atualizar_preview(image)

        result = self.model.predict(
            image,
            device="cpu",
            classes=CLASSES,
            conf=CONF,
            verbose=False,
        )[0]

        encontrados = {grupo: False for grupo in GRUPOS}
        for box in result.boxes:
            cls_id = int(box.cls[0])
            for grupo, ids in GRUPOS.items():
                if cls_id in ids:
                    encontrados[grupo] = True

        possui_algum = any(encontrados.values())
        self.resumo_var.set(
            f"Possui algum desses objetos: {'Sim' if possui_algum else 'Nao'}"
        )
        for grupo, achou in encontrados.items():
            self.detalhe_vars[grupo].set(
                f"{grupo.capitalize()}: {'Sim' if achou else 'Nao'}"
            )


if __name__ == "__main__":
    root = tk.Tk()
    AppDetector(root)
    root.mainloop()