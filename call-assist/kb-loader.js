const fs = require('fs');
const path = require('path');

let knowledgeBase = '';

function collectMdFiles(dir) {
  const results = [];
  if (!fs.existsSync(dir)) return results;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectMdFiles(full));
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      results.push(full);
    }
  }
  return results;
}

async function loadKnowledgeBase() {
  const kbDir = path.join(__dirname, 'knowledge-base');

  if (!fs.existsSync(kbDir)) {
    fs.mkdirSync(kbDir, { recursive: true });
    console.warn('⚠  Created empty knowledge-base/ — add .md files there.');
    return 0;
  }

  const files = collectMdFiles(kbDir);
  if (files.length === 0) {
    console.warn('⚠  No .md files in knowledge-base/');
    return 0;
  }

  const sections = files.map(filePath => {
    const content = fs.readFileSync(filePath, 'utf-8').trim();
    const rel = path.relative(kbDir, filePath).replace(/\\/g, '/');
    return `### ${rel}\n\n${content}`;
  });

  knowledgeBase = sections.join('\n\n---\n\n');
  return files.length;
}

function getKnowledgeBase() {
  return knowledgeBase || '(No knowledge base loaded — add .md files to knowledge-base/)';
}

module.exports = { loadKnowledgeBase, getKnowledgeBase };
