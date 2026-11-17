import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { 
    CheckCircle2, ArrowRight, Target, Sparkles, BookOpen, 
    FileText, Compass, Check, ShieldCheck, ChevronRight
} from 'lucide-react';

export function Landing() {
    return (
        <div className="space-y-20 sm:space-y-28">
            {/* HERO SECTION */}
            <section className="pt-6 sm:pt-12 text-center max-w-4xl mx-auto space-y-8">
                {/* Editorial Pill */}
                <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#EFF5F0] border border-[#DCE7DD] text-[#263D35] text-xs font-semibold tracking-wide">
                    <Sparkles size={14} className="text-[#C47D55]" />
                    <span>Thoughtful Career Intelligence & ATS Alignment</span>
                </div>

                {/* Main Headline */}
                <h1 className="font-serif text-4xl sm:text-6xl lg:text-7xl font-bold tracking-tight text-[#282B29] leading-[1.1]">
                    Bridge the distance between where you are and where you want to lead<span className="text-[#C47D55]">.</span>
                </h1>

                {/* Subtitle */}
                <p className="text-base sm:text-xl text-[#77766F] max-w-2xl mx-auto font-normal leading-relaxed">
                    Upload your resume, paste any target Job Description, and receive an objective ATS fit analysis, missing keyword breakdown, and a tailored 5-week learning curriculum.
                </p>

                {/* Action Row */}
                <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
                    <Link to="/dashboard" className="w-full sm:w-auto">
                        <Button size="lg" className="w-full sm:w-auto px-8 py-3.5 text-base bg-[#263D35] text-white hover:bg-[#1B2C26] shadow-sm flex items-center justify-center gap-2">
                            <span>Analyze Your Resume</span>
                            <ArrowRight size={16} />
                        </Button>
                    </Link>
                    <Link to="/dashboard" className="w-full sm:w-auto">
                        <Button size="lg" variant="outline" className="w-full sm:w-auto px-7 py-3.5 text-base">
                            Explore Sample JDs
                        </Button>
                    </Link>
                </div>

                {/* Subtle reassurance */}
                <div className="flex items-center justify-center gap-6 text-xs text-[#77766F] pt-2">
                    <span className="flex items-center gap-1.5"><Check size={14} className="text-[#263D35]" /> Instant Analysis</span>
                    <span>•</span>
                    <span className="flex items-center gap-1.5"><Check size={14} className="text-[#263D35]" /> No Sign-In Required</span>
                    <span>•</span>
                    <span className="flex items-center gap-1.5"><Check size={14} className="text-[#263D35]" /> Large 50,000+ Char JDs</span>
                </div>
            </section>

            {/* EDITORIAL VISUAL PREVIEW CARD */}
            <section className="max-w-4xl mx-auto">
                <div className="bg-white border border-[#E8E5DE] rounded-3xl p-6 sm:p-10 shadow-card relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-64 h-64 bg-[#EFF5F0] rounded-full blur-3xl -z-10 pointer-events-none"></div>

                    {/* Preview Top Bar */}
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 mb-6 border-b border-[#F0ECE4] gap-4">
                        <div>
                            <div className="flex items-center gap-2 mb-1">
                                <span className="text-xs uppercase tracking-wider font-bold text-[#77766F]">Sample Analysis</span>
                                <span className="text-[#E8E5DE]">•</span>
                                <span className="text-xs font-semibold text-[#263D35]">Generative AI Engineer</span>
                            </div>
                            <h3 className="text-lg font-bold text-[#282B29]">Resume vs. Job Description Match</h3>
                        </div>
                        <div className="flex items-center gap-3">
                            <span className="text-xs text-[#77766F]">ATS Match Score:</span>
                            <span className="px-3 py-1 rounded-full text-sm font-extrabold bg-[#EFF5F0] text-[#263D35] border border-[#DCE7DD]">
                                82% Match
                            </span>
                        </div>
                    </div>

                    {/* Preview Body */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {/* Matched Keywords */}
                        <div className="bg-[#FAF9F5] p-5 rounded-2xl border border-[#EFECE6] space-y-3">
                            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#263D35]">
                                <CheckCircle2 size={16} className="text-[#263D35]" /> Matched Keywords (8)
                            </div>
                            <p className="text-xs text-[#77766F]">Skills found in candidate resume requested by employer:</p>
                            <div className="flex flex-wrap gap-1.5">
                                {["Python", "FastAPI", "PyTorch", "REST APIs", "SQL", "Git"].map((kw, i) => (
                                    <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-medium bg-white text-[#263D35] border border-[#DCE7DD] shadow-subtle">
                                        {kw}
                                    </span>
                                ))}
                            </div>
                        </div>

                        {/* Missing Keywords */}
                        <div className="bg-[#FAF9F5] p-5 rounded-2xl border border-[#EFECE6] space-y-3">
                            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#C47D55]">
                                <Target size={16} className="text-[#C47D55]" /> High-Priority Missing Gaps (4)
                            </div>
                            <p className="text-xs text-[#77766F]">Essential tools in the job posting to master:</p>
                            <div className="flex flex-wrap gap-1.5">
                                {["Vector Databases", "LangChain", "Docker", "Kubernetes"].map((kw, i) => (
                                    <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[#FAF1EC] text-[#C47D55] border border-[#F0D8CC]">
                                        {kw}
                                    </span>
                                ))}
                            </div>
                        </div>
                    </div>

                    {/* Timeline Peek */}
                    <div className="mt-6 pt-6 border-t border-[#F0ECE4] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs text-[#77766F]">
                        <span className="flex items-center gap-2">
                            <Compass size={16} className="text-[#263D35]" />
                            <span>Generates tailored 5-week study roadmap with free verified resources.</span>
                        </span>
                        <Link to="/dashboard" className="text-[#263D35] font-semibold hover:underline flex items-center gap-1">
                            Try with your resume <ChevronRight size={14} />
                        </Link>
                    </div>
                </div>
            </section>

            {/* THREE PILLARS / FEATURES */}
            <section className="max-w-6xl mx-auto space-y-10">
                <div className="text-center max-w-2xl mx-auto space-y-3">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#C47D55]">Core Architecture</span>
                    <h2 className="font-serif text-3xl sm:text-4xl font-bold text-[#282B29]">Designed for clarity, depth, and tangible career progress.</h2>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Card 1 */}
                    <div className="bg-white border border-[#E8E5DE] rounded-2xl p-7 shadow-subtle hover:shadow-card transition-all space-y-4">
                        <div className="w-12 h-12 rounded-xl bg-[#EFF5F0] text-[#263D35] flex items-center justify-center">
                            <FileText size={24} />
                        </div>
                        <h3 className="text-lg font-bold text-[#282B29]">Resume Skill Extraction</h3>
                        <p className="text-sm text-[#77766F] leading-relaxed">
                            Upload PDF, DOCX, or text files. Our parser extracts technical abilities, frameworks, education, and projects without losing nuance.
                        </p>
                    </div>

                    {/* Card 2 */}
                    <div className="bg-white border border-[#E8E5DE] rounded-2xl p-7 shadow-subtle hover:shadow-card transition-all space-y-4">
                        <div className="w-12 h-12 rounded-xl bg-[#E9E3D9] text-[#282B29] flex items-center justify-center">
                            <Target size={24} />
                        </div>
                        <h3 className="text-lg font-bold text-[#282B29]">Job Description Matching</h3>
                        <p className="text-sm text-[#77766F] leading-relaxed">
                            Paste entire multi-page job postings with generous 50,000+ character capacity. Discover exact keyword matches and critical omissions.
                        </p>
                    </div>

                    {/* Card 3 */}
                    <div className="bg-white border border-[#E8E5DE] rounded-2xl p-7 shadow-subtle hover:shadow-card transition-all space-y-4">
                        <div className="w-12 h-12 rounded-xl bg-[#FAF1EC] text-[#C47D55] flex items-center justify-center">
                            <BookOpen size={24} />
                        </div>
                        <h3 className="text-lg font-bold text-[#282B29]">5-Week Learning Path</h3>
                        <p className="text-sm text-[#77766F] leading-relaxed">
                            Receive a structured, week-by-week plan tailored specifically to bridge the exact keywords missing from your target role.
                        </p>
                    </div>
                </div>
            </section>

            {/* HOW IT WORKS / TIMELINE */}
            <section className="max-w-4xl mx-auto bg-white border border-[#E8E5DE] rounded-3xl p-8 sm:p-12 shadow-card space-y-8">
                <div className="text-center space-y-2">
                    <h2 className="font-serif text-2xl sm:text-3xl font-bold text-[#282B29]">A simple, three-step methodology</h2>
                    <p className="text-sm text-[#77766F]">From raw resume to personalized interview readiness.</p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4">
                    <div className="space-y-2">
                        <div className="text-xs font-mono font-bold text-[#C47D55] uppercase tracking-wider">Step 01</div>
                        <h4 className="font-bold text-base text-[#282B29]">Upload Credentials</h4>
                        <p className="text-xs text-[#77766F] leading-relaxed">Provide your current resume in PDF, Word, or plain text format.</p>
                    </div>

                    <div className="space-y-2">
                        <div className="text-xs font-mono font-bold text-[#C47D55] uppercase tracking-wider">Step 02</div>
                        <h4 className="font-bold text-base text-[#282B29]">Target Job Description</h4>
                        <p className="text-xs text-[#77766F] leading-relaxed">Paste the job description of the exact opening or choose from our presets.</p>
                    </div>

                    <div className="space-y-2">
                        <div className="text-xs font-mono font-bold text-[#C47D55] uppercase tracking-wider">Step 03</div>
                        <h4 className="font-bold text-base text-[#282B29]">Execute the Roadmap</h4>
                        <p className="text-xs text-[#77766F] leading-relaxed">Follow the 5-week schedule and master curated free documentation & courses.</p>
                    </div>
                </div>

                <div className="pt-6 border-t border-[#F0ECE4] text-center">
                    <Link to="/dashboard">
                        <Button size="md" className="bg-[#263D35] text-white hover:bg-[#1B2C26] px-8">
                            Launch Career Hub Now
                        </Button>
                    </Link>
                </div>
            </section>
        </div>
    );
}
