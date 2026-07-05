import { defineCollection, z } from 'astro:content';

const pages = defineCollection({
  type: 'content',
  schema: z.object({
    title: z.string(),
    description: z.string().optional().default(''),
    section: z.string(),
    legacySource: z.string().optional(),
  }),
});

export const collections = { pages };
