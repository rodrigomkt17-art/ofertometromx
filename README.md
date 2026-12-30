# Ofertómetro MX

Ofertas de Mercado Libre calificadas con un medidor de 4 niveles:
🟢 Buena (15–29 %) · 🟡 Muy buena (30–44 %) · 🟠 Ofertón (45–59 %) · 🔴 Está que arde (60 %+).

## Cómo usarlo hoy

1. Edita `productos.txt` y pon un link de Mercado Libre por línea.
2. En la pestaña **Actions** elige **Generar contenido** → **Run workflow**.
3. Al terminar, descarga **contenido-del-dia**. Trae una carpeta por producto con:
   - `medidor.mp4`: video del medidor para unir al clip de la modelo.
   - `instagram.txt` y `facebook.txt`: copys listos, con aviso de afiliado.
   - `historia.txt`: link para el sticker y la destacada a la que va.
   - `foto.png` y `datos.json`: foto y datos del producto.

## Publicar

Al guardar `productos.txt`, o al lanzar **Preparar el día** con los links en el campo `links`, se generan las historias de
todos y se agendan en Facebook e Instagram los de mayor descuento: uno cada 1:45 a 2 horas, máximo 6 al día contando el de
la modelo. Los demás quedan solo en historias. El precio se revisa antes de cada post. Si Instagram bloquea la cuenta, ahí se espera y Facebook sigue.
Con un archivo `pausa-instagram.txt` en la raíz se detiene solo Instagram.

## Próximos pasos

- Selección automática de los más vendidos con la API de Mercado Libre (cuando aprueben la app).
- Publicación automática en Facebook e Instagram con la API de Meta.
- Página de link en bio.
