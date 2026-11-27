#!/usr/bin/env python3
"""
Convierte todos los .webp de una carpeta madre (recursivo) a .jpg de maxima calidad,
creando una NUEVA carpeta madre con la misma estructura de subcarpetas.
Los originales no se tocan.

Requiere: pip install pillow
Uso: edita la seccion CONFIGURACION y ejecuta:  python convertir_webp_a_jpg.py
"""
import io, shutil, sys, time
from pathlib import Path
from PIL import Image

# ======================= CONFIGURACION =======================
RUTA_ORIGEN  = r"C:\Users\TuUsuario\Desktop\carpeta_madre"        # donde estan los webp
RUTA_DESTINO = r"C:\Users\TuUsuario\Desktop\carpeta_madre_jpg"    # se creara aqui
SOLO_SIMULAR = False      # True = solo revisa y estima, no escribe nada
SOBRESCRIBIR = False      # True = reemplaza jpg que ya existan en destino
# =============================================================

def fmt(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.2f} {u}"
        n /= 1024
    return f"{n:.2f} PB"

def esperar_tecla(msg):
    print(msg, end="", flush=True)
    try:
        import msvcrt
        k = msvcrt.getwch()
    except ImportError:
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

def guardar_jpg(im, destino):
    a_rgb(im).save(
        destino, "JPEG",
        quality=100, subsampling=0, optimize=True,
        icc_profile=im.info.get("icc_profile"),
        exif=im.info.get("exif") or b"",
    )

def main():
    origen, destino = Path(RUTA_ORIGEN), Path(RUTA_DESTINO)
    if not origen.is_dir():
        sys.exit(f"No existe la carpeta de origen: {origen}")
    if origen.resolve() == destino.resolve():
        sys.exit("El destino no puede ser igual al origen.")

    archivos = [p for p in origen.rglob("*")
                if p.is_file() and p.suffix.lower() == ".webp"
                and destino.resolve() not in p.resolve().parents]
    carpetas = {p.parent for p in archivos}
    total = sum(p.stat().st_size for p in archivos)

    print(f"\nOrigen  : {origen}")
    print(f"Destino : {destino}")
    print(f"Carpetas con webp : {len(carpetas)}")
    print(f"Archivos .webp    : {len(archivos)}")
    print(f"Peso total webp   : {fmt(total)}")
    if not archivos:
        return

    print("\nVerificando que todos los archivos se puedan convertir...")
    fallos, animados, con_alpha = [], 0, 0
    for i, p in enumerate(archivos, 1):
        try:
            with Image.open(p) as im:
                if getattr(im, "is_animated", False) and im.n_frames > 1:
                    animados += 1
                if "A" in im.getbands():
                    con_alpha += 1
                im.load()
        except Exception as e:
            fallos.append((p, e))
        if i % 100 == 0:
            print(f"  {i}/{len(archivos)}")
    print(f"  OK: {len(archivos)-len(fallos)} | con transparencia (fondo blanco): {con_alpha} "
          f"| animados (solo 1er cuadro): {animados} | con error: {len(fallos)}")
    for p, e in fallos[:10]:
        print(f"  ERROR {p}: {e}")

    muestra = archivos[:: max(1, len(archivos)//20)][:20]
    e_in = e_out = 0
    for p in muestra:
        try:
            with Image.open(p) as im:
                buf = io.BytesIO()
                a_rgb(im).save(buf, "JPEG", quality=100, subsampling=0, optimize=True)
                e_in += p.stat().st_size
                e_out += buf.tell()
        except Exception:
            pass
    if e_in:
        est = total * e_out / e_in
        print(f"\nPeso estimado de los JPG: ~{fmt(est)} (muestra de {len(muestra)} archivos)")
        try:
            base = destino if destino.exists() else destino.parent
            libre = shutil.disk_usage(base).free
            print(f"Espacio libre en destino : {fmt(libre)}"
                  + ("   <-- INSUFICIENTE" if libre < est * 1.1 else ""))
        except Exception:
            pass

    if SOLO_SIMULAR:
        print("\nSIMULACION terminada. No se escribio nada.")
        return

    k = esperar_tecla("\nPresiona una tecla para convertir, o ESC para cancelar... ")
    if k == "\x1b":
        sys.exit("Cancelado.")

    ok = saltados = 0
    errores = []
    t0 = time.time()
    for i, p in enumerate(archivos, 1):
        dst = (destino / p.relative_to(origen)).with_suffix(".jpg")
        if dst.exists() and not SOBRESCRIBIR:
            saltados += 1
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(p) as im:
                guardar_jpg(im, dst)
            ok += 1
        except Exception as e:
            errores.append((p, e))
            if dst.exists():
                dst.unlink()
        if i % 50 == 0 or i == len(archivos):
            print(f"  {i}/{len(archivos)}  ({time.time()-t0:.0f}s)")

    print(f"\nListo. Convertidos: {ok} | saltados: {saltados} | errores: {len(errores)}")
    for p, e in errores:
        print(f"  ERROR {p}: {e}")

if __name__ == "__main__":
    main()