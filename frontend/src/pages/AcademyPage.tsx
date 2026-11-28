import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, CheckCircle2, GraduationCap, MessageSquareQuote, Search } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { Badge, Button, Card, EmptyState, Modal, Skeleton } from "../components/ui/primitives";
import type { LearningModule } from "../types";

export function AcademyPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [activeModule, setActiveModule] = useState<LearningModule | null>(null);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [quizFeedback, setQuizFeedback] = useState<{ is_correct: boolean; explanation: string } | null>(null);

  const { data: modules = [], isLoading } = useQuery({
    queryKey: ["academy-modules", category, search],
    queryFn: () => {
      const p: Record<string, string> = {};
      if (category !== "All") p.category = category;
      if (search) p.search = search;
      return api.listAcademyModules(p);
    },
  });

  const categories = ["All", ...Array.from(new Set(modules.map((m) => m.category)))];
  const completedCount = modules.filter((m) => m.completed).length;

  const openModule = (m: LearningModule) => {
    setActiveModule(m);
    setSelectedOption(null);
    setQuizFeedback(null);
  };

  const handleSubmitQuiz = async () => {
    if (!activeModule || selectedOption === null) return;
    try {
      const res = await api.submitAcademyProgress({
        module_id: activeModule.id,
        selected_option_index: selectedOption,
        mark_completed: true,
      });
      setQuizFeedback({ is_correct: res.is_correct, explanation: res.explanation });
      queryClient.invalidateQueries({ queryKey: ["academy-modules"] });
      notify(res.is_correct ? "Correct Answer!" : "Quiz Submitted", res.is_correct ? "success" : "info");
    } catch (err: any) {
      notify("Submission Failed", "error", err?.message);
    }
  };

  return (
    <div className="space-y-5">
      <Card className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-[#192B25] flex items-center gap-2">
            <GraduationCap className="h-5 w-5 text-[#13856A]" />
            Mitra Academy — Real Estate Playbooks &amp; Terminology
          </h2>
          <p className="text-xs text-[#68766F] mt-1">
            Practical Indian real estate training for independent consultants. Educational guidance only — not legal or financial advice.
          </p>
        </div>
        <Badge tone="emerald">
          Completed: {completedCount} / {modules.length} Modules
        </Badge>
      </Card>

      <Card className="p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-[#68766F] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search topics (RERA, Carpet Area, Sale Deed, Discount...)"
            className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select
          aria-label="Filter academy by category"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </Card>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-44" />
          ))}
        </div>
      ) : modules.length === 0 ? (
        <EmptyState
          icon={<BookOpen className="h-6 w-6" />}
          title="No learning modules match"
          description="Try clearing your search or category filter."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {modules.map((m) => (
            <Card key={m.id} className="p-5 flex flex-col justify-between space-y-3">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="neutral">{m.category}</Badge>
                  {m.completed && (
                    <Badge tone="success">
                      <CheckCircle2 className="h-3 w-3" /> Completed
                    </Badge>
                  )}
                </div>
                <h3 className="text-base font-bold text-[#192B25] mt-2">{m.title}</h3>
                <p className="text-xs text-[#68766F] mt-1 leading-relaxed">{m.summary}</p>
              </div>
              <div className="flex justify-end">
                <Button size="sm" variant="secondary" onClick={() => openModule(m)}>
                  Open Lesson &amp; Quiz
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Module Detail + Quiz Modal */}
      <Modal
        open={activeModule !== null}
        onClose={() => setActiveModule(null)}
        title={activeModule?.title || ""}
        subtitle={activeModule?.category}
        maxWidth="max-w-2xl"
      >
        {activeModule && (
          <div className="space-y-4 text-sm">
            <div className="whitespace-pre-line text-[#192B25] leading-relaxed">{activeModule.content_markdown}</div>

            <div className="rounded-xl bg-[#F7F8F5] p-3.5 border border-[#E5EAE6]">
              <p className="text-xs font-bold text-[#08634F] uppercase">Practical Example</p>
              <p className="text-xs text-[#192B25] mt-1">{activeModule.practical_example}</p>
            </div>

            <div className="rounded-xl bg-[#E7F4F0] p-3.5 border border-[#C6E6DC]">
              <p className="text-xs font-bold text-[#08634F] uppercase flex items-center gap-1.5">
                <MessageSquareQuote className="h-3.5 w-3.5" /> Ready Conversation Script
              </p>
              <p className="text-xs text-[#192B25] mt-1 italic">{activeModule.conversation_script}</p>
            </div>

            {/* Short Quiz */}
            <div className="rounded-xl border border-[#E5EAE6] p-4 space-y-2.5">
              <p className="text-xs font-bold text-[#192B25]">Quick Check Quiz</p>
              <p className="text-sm font-medium">{activeModule.quiz_question}</p>
              <div className="space-y-1.5">
                {activeModule.quiz_options.map((opt, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setSelectedOption(idx)}
                    className={`w-full text-left rounded-xl border px-3 py-2 text-xs font-medium ${
                      selectedOption === idx
                        ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F]"
                        : "border-[#E5EAE6] bg-white hover:bg-[#F7F8F5]"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
              <Button size="sm" onClick={handleSubmitQuiz} disabled={selectedOption === null}>
                Submit Answer &amp; Mark Complete
              </Button>
              {quizFeedback && (
                <p className={`text-xs font-medium ${quizFeedback.is_correct ? "text-[#1A7454]" : "text-[#9A6315]"}`}>
                  {quizFeedback.is_correct ? "Correct! " : "Not quite — "}
                  {quizFeedback.explanation}
                </p>
              )}
            </div>

            <p className="text-[11px] text-[#68766F] border-t border-[#E5EAE6] pt-2">{activeModule.disclaimer}</p>
          </div>
        )}
      </Modal>
    </div>
  );
}
