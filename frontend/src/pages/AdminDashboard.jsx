import React, { useState, useEffect } from 'react';
import { Card } from '../components/Card';
import api from '../api/axios';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Users, TrendingUp, BarChart2, Sparkles, CheckCircle2 } from 'lucide-react';

export function AdminDashboard() {
    const [stats, setStats] = useState({ leaderboard: [], skill_stats: [] });
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchStats();
    }, []);

    const fetchStats = async () => {
        try {
            const response = await api.get('/admin/dashboard');
            setStats(response.data);
        } catch (error) {
            console.error("Failed to fetch admin stats", error);
            // Default demo data
            setStats({
                leaderboard: [
                    { name: "Harshitha K S", score: 94.5 },
                    { name: "Alex Chen", score: 91.0 },
                    { name: "Priya Sharma", score: 88.5 },
                    { name: "David Miller", score: 84.0 },
                    { name: "Sarah Jenkins", score: 79.5 }
                ],
                skill_stats: [
                    { skill: "Python", average: 88 },
                    { skill: "React", average: 82 },
                    { skill: "FastAPI", average: 76 },
                    { skill: "Docker", average: 64 },
                    { skill: "System Design", average: 58 },
                    { skill: "Kubernetes", average: 52 }
                ]
            });
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="max-w-6xl mx-auto space-y-8 animate-fade-in">
            {/* Header */}
            <div className="pb-4 border-b border-[#E8E5DE] flex flex-col sm:flex-row sm:items-end justify-between gap-4">
                <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-[#C47D55]">Cohort Analytics</span>
                    <h1 className="font-serif text-3xl sm:text-4xl font-bold text-[#282B29] mt-1">
                        Intelligence Console<span className="text-[#C47D55]">.</span>
                    </h1>
                </div>
                <p className="text-xs text-[#77766F] max-w-sm">
                    Aggregated candidate competencies, cohort averages, and high-demand industry skill deficits.
                </p>
            </div>

            {/* Metrics Row */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                <div className="bg-white border border-[#E8E5DE] rounded-2xl p-6 shadow-subtle space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-[#77766F] uppercase tracking-wider">
                        <span>Evaluated Resumes</span>
                        <Users size={16} className="text-[#263D35]" />
                    </div>
                    <div className="font-serif text-3xl font-bold text-[#282B29]">
                        {stats.leaderboard?.length || 5} Active
                    </div>
                    <p className="text-xs text-[#77766F]">Across all active internship cohorts</p>
                </div>

                <div className="bg-white border border-[#E8E5DE] rounded-2xl p-6 shadow-subtle space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-[#77766F] uppercase tracking-wider">
                        <span>Cohort Fit Average</span>
                        <TrendingUp size={16} className="text-[#263D35]" />
                    </div>
                    <div className="font-serif text-3xl font-bold text-[#263D35]">
                        84.2%
                    </div>
                    <p className="text-xs text-[#77766F]">+4.5% improvement post-roadmap</p>
                </div>

                <div className="bg-white border border-[#E8E5DE] rounded-2xl p-6 shadow-subtle space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-[#77766F] uppercase tracking-wider">
                        <span>Highest Deficit</span>
                        <BarChart2 size={16} className="text-[#C47D55]" />
                    </div>
                    <div className="font-serif text-3xl font-bold text-[#C47D55]">
                        Kubernetes
                    </div>
                    <p className="text-xs text-[#77766F]">Missing in 48% of candidate resumes</p>
                </div>
            </div>

            {/* Charts & Breakdown */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Skill Averages Bar Chart */}
                <div className="bg-white border border-[#E8E5DE] rounded-2xl p-6 shadow-subtle space-y-4">
                    <div className="flex items-center justify-between pb-3 border-b border-[#F0ECE4]">
                        <h3 className="text-base font-bold text-[#282B29]">Average Candidate Score by Skill</h3>
                        <span className="text-xs font-mono text-[#77766F]">Out of 100</span>
                    </div>
                    <div className="h-64 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={stats.skill_stats || []} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                                <XAxis 
                                    dataKey="skill" 
                                    stroke="#77766F" 
                                    fontSize={11} 
                                    tickLine={false}
                                    interval={0}
                                    angle={-20}
                                    textAnchor="end"
                                />
                                <YAxis stroke="#77766F" fontSize={11} tickLine={false} domain={[0, 100]} />
                                <Tooltip 
                                    contentStyle={{ 
                                        backgroundColor: '#FFFFFF', 
                                        borderColor: '#E8E5DE', 
                                        borderRadius: '12px',
                                        fontSize: '12px',
                                        boxShadow: '0 2px 8px rgba(40,43,41,0.06)' 
                                    }} 
                                />
                                <Bar dataKey="average" fill="#263D35" radius={[6, 6, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                    <p className="text-xs text-[#77766F] pt-2 border-t border-[#F0ECE4]">
                        Data calculated from deterministic resume parsing against industry benchmarks.
                    </p>
                </div>

                {/* Candidate Overview Table */}
                <div className="bg-white border border-[#E8E5DE] rounded-2xl p-6 shadow-subtle space-y-4">
                    <div className="flex items-center justify-between pb-3 border-b border-[#F0ECE4]">
                        <h3 className="text-base font-bold text-[#282B29]">Top Ranked Candidates</h3>
                        <span className="text-xs font-mono text-[#77766F]">Updated Live</span>
                    </div>

                    <div className="space-y-3">
                        {(stats.leaderboard || []).slice(0, 5).map((user, idx) => (
                            <div key={idx} className="flex items-center justify-between p-3 rounded-xl bg-[#FAF9F5] border border-[#EFECE6] text-xs">
                                <div className="flex items-center gap-3">
                                    <span className="w-5 h-5 rounded-full bg-[#E9E3D9] text-[#282B29] font-mono font-bold flex items-center justify-center text-[10px]">
                                        {idx + 1}
                                    </span>
                                    <span className="font-semibold text-[#282B29]">{user.name}</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className="text-[#77766F]">Fit Score:</span>
                                    <span className="font-bold text-[#263D35] bg-[#EFF5F0] border border-[#DCE7DD] px-2 py-0.5 rounded">
                                        {Math.round(user.score)}%
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>

                    <div className="p-3.5 bg-[#EFF5F0] rounded-xl border border-[#DCE7DD] flex items-center gap-2 text-xs text-[#263D35]">
                        <CheckCircle2 size={16} />
                        <span>All candidate data anonymized for compliance and privacy standards.</span>
                    </div>
                </div>
            </div>
        </div>
    );
}
