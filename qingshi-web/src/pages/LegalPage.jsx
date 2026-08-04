import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import ScrollReveal from '../components/guide/ScrollReveal';
import userAgreement from '../documents/user_agreement.md?raw';
import privacyAgreement from '../documents/privacy_agreement.md?raw';

const documents = {
  terms: { content: userAgreement, title: '使用条款' },
  privacy: { content: privacyAgreement, title: '隐私政策' },
};

// 简易 Markdown 渲染：处理标题、加粗、段落、列表
function renderMarkdown(md) {
  const lines = md.split('\n');
  const elements = [];
  let listBuffer = [];

  const flushList = (key) => {
    if (listBuffer.length === 0) return;
    elements.push(
      <ul key={`list-${key}`} className="list-disc pl-6 my-3 space-y-1.5 text-qingshi-text/80">
        {listBuffer.map((item, i) => (
          <li key={i} className="leading-relaxed">{renderInline(item)}</li>
        ))}
      </ul>
    );
    listBuffer = [];
  };

  lines.forEach((line, idx) => {
    const trimmed = line.trim();

    // 空行
    if (trimmed === '') {
      flushList(idx);
      return;
    }

    // 标题
    const h1Match = trimmed.match(/^# (.+)$/);
    const h2Match = trimmed.match(/^## (.+)$/);
    const h3Match = trimmed.match(/^### (.+)$/);

    if (h1Match) {
      flushList(idx);
      elements.push(
        <h1 key={idx} className="font-serif-cn text-3xl font-bold text-qingshi-text mt-2 mb-4">
          {renderInline(h1Match[1])}
        </h1>
      );
      return;
    }
    if (h2Match) {
      flushList(idx);
      elements.push(
        <h2 key={idx} className="font-serif-cn text-2xl font-semibold text-qingshi-text mt-8 mb-3 pb-2 border-b border-qingshi-primary/15">
          {renderInline(h2Match[1])}
        </h2>
      );
      return;
    }
    if (h3Match) {
      flushList(idx);
      elements.push(
        <h3 key={idx} className="font-serif-cn text-xl font-semibold text-qingshi-text mt-6 mb-2">
          {renderInline(h3Match[1])}
        </h3>
      );
      return;
    }

    // 列表项
    if (/^[-*] /.test(trimmed) || /^\d+\.\s/.test(trimmed)) {
      const itemText = trimmed.replace(/^[-*]\s+/, '').replace(/^\d+\.\s+/, '');
      listBuffer.push(itemText);
      return;
    }

    // 普通段落
    flushList(idx);
    elements.push(
      <p key={idx} className="text-qingshi-text/80 leading-relaxed my-2.5">
        {renderInline(trimmed)}
      </p>
    );
  });

  flushList('final');
  return elements;
}

// 处理行内加粗 **text**
function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-qingshi-text">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
}

const LegalPage = () => {
  const { type } = useParams();
  const navigate = useNavigate();
  const doc = documents[type] || documents.terms;

  return (
    <div className="min-h-screen bg-paper-texture py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto">
        <ScrollReveal>
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-qingshi-primary hover:text-qingshi-dark transition-colors mb-8"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>返回</span>
          </button>
        </ScrollReveal>

        <ScrollReveal delay={0.1}>
          <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-md p-8 sm:p-12">
            <article className="max-w-none">
              {renderMarkdown(doc.content)}
            </article>
          </div>
        </ScrollReveal>
      </div>
    </div>
  );
};

export default LegalPage;