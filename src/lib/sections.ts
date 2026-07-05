// Section metadata for nav + homepage. Order matches the old site's
// broad user journey: thinking about it -> resigning -> what's next,
// with reference material (letters, tools, articles) alongside.
export interface SectionMeta {
  slug: string;
  title: string;
  description: string;
}

export const sections: SectionMeta[] = [
  { slug: 'home', title: 'Home', description: 'Where someone just quit your next job.' },
  { slug: 'thinkingaboutquitting', title: 'Thinking About Quitting', description: 'Weighing up whether it’s time to go.' },
  { slug: 'resigning', title: 'Resigning', description: 'How to resign with style and dignity.' },
  { slug: 'letters', title: 'Resignation Letters', description: 'Template letters for every kind of exit.' },
  { slug: 'resignationkit', title: 'Resignation Kit', description: 'Practical guidance for your notice period.' },
  { slug: 'financialcentre', title: 'Financial Centre', description: 'Calculators for holiday pay and commission.' },
  { slug: 'jobseekers', title: 'Job Seekers', description: 'CVs, interviews and finding what’s next.' },
  { slug: 'workinglife', title: 'Working Life', description: 'Articles on office life and career culture.' },
  { slug: 'inwork', title: 'In Work', description: 'Surviving day-to-day working life.' },
  { slug: 'employers', title: 'Employers', description: 'Advice from the other side of the desk.' },
  { slug: 'whatsnext', title: 'What’s Next', description: 'Travel, study, business — life after resigning.' },
  { slug: 'articles', title: 'Articles', description: 'Editorial and opinion.' },
];

export function toRoute(slug: string): string {
  // "financialcentre/default" -> "financialcentre" (section index)
  // "letters/alien_resign" -> "letters/alien_resign"
  return slug.replace(/(^|\/)default$/, '').replace(/\/$/, '');
}

export function sectionMeta(slug: string): SectionMeta {
  return (
    sections.find((s) => s.slug === slug) ?? {
      slug,
      title: slug,
      description: '',
    }
  );
}
