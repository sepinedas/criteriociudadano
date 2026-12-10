import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const articulos = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/articulos' }),
  schema: ({ image }) =>
    z.object({
      title: z.string(),
      description: z.string(),
      date: z.coerce.date(),
      updated: z.coerce.date().optional(),
      tipo: z.enum(['analisis', 'opinion']),
      temas: z.array(z.string()).default([]),
      image: image().optional(),
      imageAlt: z.string().optional(),
      // Crédito de la foto de portada (autor, licencia, fuente) y enlace opcional a su origen
      imageCredit: z.string().optional(),
      imageCreditUrl: z.string().url().optional(),
      // Texto sugerido para compartir en X (si no se pone, se usa el título)
      tweet: z.string().optional(),
      draft: z.boolean().default(false),
    }),
});

export const collections = { articulos };
