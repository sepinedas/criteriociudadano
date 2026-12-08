import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { getArticulos } from '../lib';
import { SITE } from '../config';

export async function GET(context: APIContext) {
  const articulos = await getArticulos();
  return rss({
    title: SITE.name,
    description: SITE.description,
    site: context.site ?? SITE.url,
    customData: '<language>es-CR</language>',
    items: articulos.map((a) => ({
      title: a.data.title,
      description: a.data.description,
      pubDate: a.data.date,
      link: `/articulos/${a.id}/`,
      categories: a.data.temas,
    })),
  });
}
