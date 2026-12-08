// Datos generales del sitio. Cambiá aquí el nombre, la descripción o tu usuario de X.
export const SITE = {
  name: 'Criterio Ciudadano',
  description:
    'Análisis y opinión sobre la vida pública de Costa Rica: datos, fuentes y criterio propio.',
  url: 'https://criteriociudadanocr.com',
  xHandle: 'crit_ciudadano',
  lang: 'es-CR',
  defaultImage: '/foto-perfil.png',
};

export const TIPOS = {
  analisis: { label: 'Análisis', plural: 'Análisis', path: '/analisis' },
  opinion: { label: 'Opinión', plural: 'Opinión', path: '/opinion' },
} as const;

export function slugify(s: string) {
  return s
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');
}

export function formatDate(d: Date) {
  return d.toLocaleDateString('es-CR', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    // Las fechas del frontmatter (2026-12-08) se leen en UTC
    timeZone: 'UTC',
  });
}
