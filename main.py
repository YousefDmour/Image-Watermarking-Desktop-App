"""Tkinter interface for applying watermarks to batches of images."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from watermarking import (
    POSITIONS,
    SUPPORTED_EXTENSIONS,
    unique_output_path,
    watermark_file,
)


class WatermarkApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Automatic Image Watermarking")
        self.root.geometry("720x650")
        self.root.minsize(620, 560)
        self.image_paths: list[Path] = []
        self.mode = tk.StringVar(value="text")
        self.output_dir = tk.StringVar()
        self.text = tk.StringVar(value="example.com")
        self.logo_path = tk.StringVar()
        self.font_size = tk.IntVar(value=36)
        self.logo_scale = tk.IntVar(value=20)
        self.opacity = tk.IntVar(value=80)
        self.position = tk.StringVar(value="bottom-right")
        self.status = tk.StringVar(value="Select one or more images to begin.")

        self._build_interface()
        self._update_mode()

    def _build_interface(self) -> None:
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        ttk.Label(
            main,
            text="Add a watermark to a batch of photos",
            font=("TkDefaultFont", 15, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        images = ttk.LabelFrame(main, text="Images", padding=10)
        images.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        images.columnconfigure(0, weight=1)
        images.rowconfigure(0, weight=1)

        self.image_list = tk.Listbox(images, selectmode=tk.EXTENDED, height=8)
        self.image_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(images, orient="vertical", command=self.image_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.image_list.configure(yscrollcommand=scrollbar.set)
        image_buttons = ttk.Frame(images)
        image_buttons.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(image_buttons, text="Add images...", command=self._add_images).pack(
            side="left"
        )
        ttk.Button(
            image_buttons, text="Remove selected", command=self._remove_selected
        ).pack(side="left", padx=(8, 0))
        ttk.Button(image_buttons, text="Clear list", command=self._clear_images).pack(
            side="left", padx=(8, 0)
        )

        settings = ttk.LabelFrame(main, text="Watermark", padding=10)
        settings.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        settings.columnconfigure(1, weight=1)

        ttk.Radiobutton(
            settings, text="Text", variable=self.mode, value="text",
            command=self._update_mode,
        ).grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(
            settings, text="Logo", variable=self.mode, value="logo",
            command=self._update_mode,
        ).grid(row=0, column=1, sticky="w")

        ttk.Label(settings, text="Text").grid(row=1, column=0, sticky="w", pady=4)
        self.text_entry = ttk.Entry(settings, textvariable=self.text)
        self.text_entry.grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Label(settings, text="Logo file").grid(row=2, column=0, sticky="w", pady=4)
        self.logo_entry = ttk.Entry(settings, textvariable=self.logo_path)
        self.logo_entry.grid(row=2, column=1, sticky="ew", pady=4)
        self.logo_button = ttk.Button(settings, text="Browse...", command=self._choose_logo)
        self.logo_button.grid(row=2, column=2, padx=(8, 0), pady=4)

        ttk.Label(settings, text="Text size").grid(row=3, column=0, sticky="w", pady=4)
        self.font_spinbox = ttk.Spinbox(
            settings, from_=1, to=300, textvariable=self.font_size, width=8
        )
        self.font_spinbox.grid(row=3, column=1, sticky="w", pady=4)
        ttk.Label(settings, text="Logo maximum size").grid(
            row=4, column=0, sticky="w", pady=4
        )
        self.logo_spinbox = ttk.Spinbox(
            settings, from_=1, to=100, textvariable=self.logo_scale, width=8
        )
        self.logo_spinbox.grid(row=4, column=1, sticky="w", pady=4)
        ttk.Label(settings, text="Opacity (%)").grid(row=5, column=0, sticky="w", pady=4)
        self.opacity_spinbox = ttk.Spinbox(
            settings, from_=0, to=100, textvariable=self.opacity, width=8
        )
        self.opacity_spinbox.grid(row=5, column=1, sticky="w", pady=4)
        ttk.Label(settings, text="Position").grid(row=6, column=0, sticky="w", pady=4)
        self.position_combo = ttk.Combobox(
            settings,
            textvariable=self.position,
            values=POSITIONS,
            state="readonly",
            width=18,
        )
        self.position_combo.grid(row=6, column=1, sticky="w", pady=4)

        output = ttk.LabelFrame(main, text="Save watermarked copies to", padding=10)
        output.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        output.columnconfigure(0, weight=1)
        ttk.Entry(output, textvariable=self.output_dir).grid(
            row=0, column=0, sticky="ew"
        )
        ttk.Button(output, text="Choose folder...", command=self._choose_output).grid(
            row=0, column=1, padx=(8, 0)
        )

        footer = ttk.Frame(main)
        footer.grid(row=4, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)
        ttk.Label(footer, textvariable=self.status, wraplength=480).grid(
            row=0, column=0, sticky="w"
        )
        self.process_button = ttk.Button(
            footer,
            text="Apply to all images",
            command=self._process_images,
        )
        self.process_button.grid(row=0, column=1, padx=(10, 0))

    def _update_mode(self) -> None:
        text_enabled = self.mode.get() == "text"
        self.text_entry.configure(state="normal" if text_enabled else "disabled")
        self.font_spinbox.configure(state="normal" if text_enabled else "disabled")
        logo_state = "disabled" if text_enabled else "normal"
        self.logo_entry.configure(state=logo_state)
        self.logo_button.configure(state=logo_state)
        self.logo_spinbox.configure(state=logo_state)

    def _add_images(self) -> None:
        extensions = " ".join(f"*{suffix}" for suffix in sorted(SUPPORTED_EXTENSIONS))
        selected = filedialog.askopenfilenames(
            title="Choose images",
            filetypes=[("Supported images", extensions), ("All files", "*.*")],
        )
        for item in selected:
            path = Path(item)
            if path not in self.image_paths:
                self.image_paths.append(path)
                self.image_list.insert(tk.END, str(path))
        self.status.set(f"{len(self.image_paths)} image(s) selected.")

    def _remove_selected(self) -> None:
        selected = list(self.image_list.curselection())
        for index in reversed(selected):
            self.image_list.delete(index)
            del self.image_paths[index]
        self.status.set(f"{len(self.image_paths)} image(s) selected.")

    def _clear_images(self) -> None:
        self.image_paths.clear()
        self.image_list.delete(0, tk.END)
        self.status.set("Select one or more images to begin.")

    def _choose_logo(self) -> None:
        selected = filedialog.askopenfilename(
            title="Choose logo",
            filetypes=[("Image files", "*.png *.webp *.jpg *.jpeg *.bmp *.tif *.tiff")],
        )
        if selected:
            self.logo_path.set(selected)

    def _choose_output(self) -> None:
        selected = filedialog.askdirectory(title="Choose output folder")
        if selected:
            self.output_dir.set(selected)

    def _process_images(self) -> None:
        if not self.image_paths:
            messagebox.showwarning("No images", "Add at least one image first.")
            return
        if not self.output_dir.get():
            messagebox.showwarning("No output folder", "Choose where to save the copies.")
            return

        mode = self.mode.get()
        if mode == "text" and not self.text.get().strip():
            messagebox.showwarning("Missing text", "Enter the text to use as a watermark.")
            return
        if mode == "logo" and not self.logo_path.get():
            messagebox.showwarning("Missing logo", "Choose a logo image first.")
            return

        try:
            font_size = self.font_size.get()
            logo_scale = self.logo_scale.get()
            opacity = self.opacity.get()
        except tk.TclError:
            messagebox.showerror("Invalid setting", "Enter whole numbers for size and opacity.")
            return

        output_dir = Path(self.output_dir.get())
        completed: list[Path] = []
        failures: list[str] = []
        for source in self.image_paths:
            destination = unique_output_path(source, output_dir)
            try:
                completed.append(
                    watermark_file(
                        source,
                        destination,
                        mode=mode,
                        text=self.text.get(),
                        logo_path=self.logo_path.get() or None,
                        font_size=font_size,
                        logo_scale=logo_scale,
                        opacity=opacity,
                        position=self.position.get(),
                    )
                )
            except (OSError, ValueError) as error:
                failures.append(f"{source.name}: {error}")

        summary = f"Watermarked {len(completed)} of {len(self.image_paths)} image(s)."
        if failures:
            summary += f" {len(failures)} failed."
        self.status.set(summary)
        if failures:
            details = "\n".join(failures[:8])
            if len(failures) > 8:
                details += f"\n...and {len(failures) - 8} more."
            messagebox.showwarning("Batch finished with errors", f"{summary}\n\n{details}")
        else:
            messagebox.showinfo("Batch finished", summary)


def main() -> None:
    root = tk.Tk()
    WatermarkApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
