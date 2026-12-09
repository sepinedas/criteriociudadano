# Criterio Ciudadano — sitio web

Sitio de análisis y opinión de **Criterio Ciudadano** ([@crit_ciudadano](https://x.com/crit_ciudadano)), publicado en **https://criteriociudadanocr.com**.

Hecho con [Astro](https://astro.build): un sitio estático, rápido y gratis de alojar en GitHub Pages. Los artículos son archivos Markdown.

## Escribir un artículo

1. Creá un archivo en `src/content/articulos/`, por ejemplo `presupuesto-2027.md`. El nombre del archivo es la dirección: `criteriociudadanocr.com/articulos/presupuesto-2027/`.
2. Empezalo con este encabezado:

```markdown
---
title: "Título del artículo"
description: "Resumen de una o dos líneas (aparece en la portada y al compartir)."
date: 2026-12-08
tipo: analisis          # analisis | opinion
temas: ["Economía", "Asamblea Legislativa"]
tweet: "Texto sugerido para el botón «Publicar en X» (opcional)"
# image: ./imagenes/portada.jpg   # opcional, idealmente 1200×630
# imageAlt: "Descripción de la imagen"
# updated: 2026-12-10   # si corregís algo
# draft: true           # borrador: no se publica
---

Aquí va el texto en Markdown...
```

Mirá `src/content/articulos/plantilla-analisis.md` como ejemplo (es un borrador, no se publica).

3. Guardá, hacé commit y push a `main`: el sitio se actualiza solo en uno o dos minutos.

También podés crear o editar artículos directamente desde github.com (botón **Add file → Create new file** dentro de `src/content/articulos/`).

## Compartir en X

Cada artículo tiene botones **Publicar en X**, WhatsApp, Facebook y **Copiar enlace**. Al pegar el enlace en X aparece una tarjeta con título, resumen e imagen (etiquetas Open Graph / Twitter Card). Si el artículo tiene `image`, se usa esa; si no, la imagen general del sitio (`public/og-image.png`).

Sugerencia: publicá un hilo corto con las ideas clave y poné el enlace al final o en una respuesta.

## Ver el sitio en tu computadora

Requiere Node.js 22 o superior.

```bash
npm install
npm run dev      # http://localhost:4321 (muestra también los borradores)
npm run build    # genera el sitio final en dist/
```

## Publicación (una sola vez)

1. En GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. En la misma página, **Custom domain**: `criteriociudadanocr.com` y activá **Enforce HTTPS** cuando esté disponible.
3. En tu proveedor del dominio, configurá el DNS:
   - Registros `A` para `@`: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - Registro `CNAME` para `www`: `sepinedas.github.io`

El archivo `public/CNAME` ya tiene el dominio. GitHub Pages en un repositorio privado requiere un plan pago; con el repositorio público es gratis.

## Estructura

```
src/
  content/articulos/   ← tus artículos (.md)
  pages/               ← portada, secciones, sobre, correcciones, RSS
  components/          ← tarjeta de artículo, botones para compartir
  layouts/Base.astro   ← encabezado, pie y etiquetas para redes
  styles/global.css    ← colores y tipografía
  config.ts            ← nombre del sitio, usuario de X, descripción
public/                ← logo, favicon, CNAME
```
