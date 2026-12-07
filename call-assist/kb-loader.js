const fs = require('fs');
const path = require('path');

let knowledgeBase = '';

async function loadKnowledgeBase() {
  const kbDir = path.join(__dirname, 'knowledge-base');

  if (!fs.existsSync(kbDir)) {
    fs.mkdirSync(kbDir, { recursive: true });
    console.warn('⚠  Created empty knowledge-base/ — add .md files there.');
    return 0;
  }

  const files = fs.readdirSync(kbDir).filter(f => f.endsWith('.md'));
  if (files.length === 0) {
    console.warn('⚠  No .md files in knowledge-base/');
    return 0;
  }

  const sections = files.map(file => {
    const content = fs.readFileSync(path.join(kbDir, file), 'utf-8').trim();
    const name = path.basename(file, '.md').replace(/-/g, ' ');
    return `### ${name}\n\n${content}`;
  });

  knowledgeBase = sections.join('\n\n---\n\n');
  return files.length;
}

function getKnowledgeBase() {
  return knowledgeBase || '(No knowledge base loaded — add .md files to knowledge-base/)';
}

module.exports = { loadKnowledgeBase, getKnowledgeBase };
