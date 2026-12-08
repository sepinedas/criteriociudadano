import { getCollection } from 'astro:content';

export async function getArticulos(tipo?: 'analisis' | 'opinion') {
  const all = await getCollection('articulos', ({ data }) =>
    import.meta.env.PROD ? !data.draft : true,
  );
  return all
    .filter((a) => !tipo || a.data.tipo === tipo)
    .sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

export function readingTime(body = '') {
  const words = body.trim().split(/\s+/).length;
  return Math.max(1, Math.round(words / 220));
}
