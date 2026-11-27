#!/usr/bin/env python3
"""
Convierte todos los .webp (recursivo) a .jpg con la maxima calidad posible.

Uso:
  python convertir_webp_a_jpg.py "C:\\ruta\\carpeta_madre"            -> escanea, muestra resumen y espera tecla
  python convertir_webp_a_jpg.py "C:\\ruta\\carpeta_madre" --simular  -> solo escanea y prueba, NO escribe nada
  python convertir_webp_a_jpg.py "C:\\ruta\\carpeta_madre" --borrar-originales

Requiere: pip install pillow
"""
import argparse, sys, time
from pathlib import Path
from PIL import Image, ImageSequence

def fmt(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.2f} {u}"
        n /= 1024
    return f"{n:.2f} PB"

def esperar_tecla(msg):
    print(msg, end="", flush=True)
    try:
        import msvcrt          # Windows
        k = msvcrt.getwch()
    except ImportError:        # Linux / Mac
        k = input()[:1] or "\n"
    print()
    return k

def a_rgb(im):
    """JPG no soporta transparencia: se compone sobre fondo blanco."""
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        fondo = Image.new("RGB", im.size, (255, 255, 255))
        fondo.paste(im, mask=im.split()[3])
        return fondo
    return im.convert("RGB")

def convertir(src: Path, dst: Path, escribir=True):
    with Image.open(src) as im:
        animado = getattr(im, "is_animated", False) and im.n_frames > 1
        rgb = a_rgb(im)
        if escribir:
            rgb.save(
                dst, "JPEG",
                quality=100,        # calidad maxima
                subsampling=0,      # 4:4:4, sin perdida de color
                optimize=True,
                icc_profile=im.info.get("icc_profile"),
                exif=im.info.get("exif") or b"",
            )
    return animado

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--simular", action="store_true", help="no escribe ningun archivo")
    ap.add_argument("--borrar-originales", action="store_true")
    ap.add_argument("--sobrescribir", action="store_true", help="reemplaza .jpg ya existentes")
    a = ap.parse_args()

    raiz = Path(a.carpeta)
    if not raiz.is_dir():
        sys.exit(f"No existe la carpeta: {raiz}")

    archivos = [p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".webp"]
    carpetas = {p.parent for p in archivos}
    total = sum(p.stat().st_size for p in archivos)
    print(f"\nCarpeta madre : {raiz}")
    print(f"Carpetas con webp : {len(carpetas)}")
    print(f"Archivos .webp    : {len(archivos)}")
    print(f"Peso total webp   : {fmt(total)}")
    print("Aviso: JPG a calidad 100 / 4:4:4 suele pesar 2x a 5x mas que el webp.\n")

    if not archivos:
        return

    # ---- Prueba de conversion en memoria (verifica que todos abren y convierten)
    print("Verificando que todos los archivos se puedan convertir...")
    fallos, animados, con_alpha = [], [], 0
    for i, p in enumerate(archivos, 1):
        try:
            with Image.open(p) as im:
                if getattr(im, "is_animated", False) and im.n_frames > 1:
                    animados.append(p)
                if "A" in im.getbands():
                    con_alpha += 1
                im.load()
        except Exception as e:
            fallos.append((p, e))
        if i % 100 == 0:
            print(f"  {i}/{len(archivos)}")
    print(f"  OK: {len(archivos)-len(fallos)} | con transparencia (fondo blanco): {con_alpha} "
          f"| animados (solo 1er cuadro): {len(animados)} | con error: {len(fallos)}")
    for p, e in fallos[:10]:
        print(f"  ERROR {p}: {e}")

    # Estimacion real con una muestra
    muestra = archivos[:: max(1, len(archivos)//20)][:20]
    import io
    est_in = est_out = 0
    for p in muestra:
        try:
            with Image.open(p) as im:
                buf = io.BytesIO()
                a_rgb(im).save(buf, "JPEG", quality=100, subsampling=0, optimize=True)
                est_in += p.stat().st_size
                est_out += buf.tell()
        except Exception:
            pass
    if est_in:
        print(f"\nPeso estimado de los JPG: ~{fmt(total * est_out / est_in)} "
              f"(muestra de {len(muestra)} archivos)")

    if a.simular:
        print("\nSIMULACION terminada. No se escribio nada.")
        return

    k = esperar_tecla("\nPresiona ENTER/tecla para convertir, o ESC / Ctrl+C para cancelar... ")
    if k == "\x1b":
        sys.exit("Cancelado.")

    ok = saltados = 0
    errores = []
    t0 = time.time()
    for i, p in enumerate(archivos, 1):
        dst = p.with_suffix(".jpg")
        if dst.exists() and not a.sobrescribir:
            saltados += 1
            continue
        try:
            convertir(p, dst)
            ok += 1
            if a.borrar_originales:
                p.unlink()
        except Exception as e:
            errores.append((p, e))
            if dst.exists():
                dst.unlink()
        if i % 50 == 0 or i == len(archivos):
            print(f"  {i}/{len(archivos)}  ({time.time()-t0:.0f}s)")

    print(f"\nListo. Convertidos: {ok} | saltados (ya existia .jpg): {saltados} | errores: {len(errores)}")
    for p, e in errores:
        print(f"  ERROR {p}: {e}")

if __name__ == "__main__":
    main()