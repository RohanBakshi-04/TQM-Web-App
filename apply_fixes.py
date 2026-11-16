import re

with open('frontend/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

print("Original length:", len(content))

# ==============================================================================
# FIX 1: Section B 10 Primary Metric Chips Click-to-Detail
# ==============================================================================
sec_b_old = '''                        <!-- SECTION B: INSTITUTIONAL OVERVIEW (10 PRIMARY METRIC CHIPS)   -->
                        <!-- ============================================================ -->
                        <div id="sa01-section-b" class="space-y-3">
                            <div class="flex items-center justify-between">
                                <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center space-x-2">
                                    <i class="fa-solid fa-sitemap text-brand-600 dark:text-brand-400"></i>
                                    <span>Section B: Institutional Overview & Capacity Footprint</span>
                                </h3>
                                <span class="text-[11px] text-slate-400 font-mono">10 Primary Operational Entities</span>
                            </div>

                            <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
                                <!-- 1. Campuses -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Campuses</span>
                                        <div class="w-8 h-8 rounded-lg bg-blue-50 dark:bg-blue-950/80 text-blue-600 dark:text-blue-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-city"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.campuses ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">North & South Campuses</div>
                                </div>

                                <!-- 2. Hostels -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Hostels</span>
                                        <div class="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-hotel"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.hostels ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Tagore, Sarojini, Teresa</div>
                                </div>

                                <!-- 3. Buildings -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Buildings</span>
                                        <div class="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-building"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.buildings ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Residential Blocks</div>
                                </div>

                                <!-- 4. Departments -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Departments</span>
                                        <div class="w-8 h-8 rounded-lg bg-purple-50 dark:bg-purple-950/80 text-purple-600 dark:text-purple-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-sitemap"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.departments ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Functional Divisions</div>
                                </div>

                                <!-- 5. Floors -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Floors</span>
                                        <div class="w-8 h-8 rounded-lg bg-cyan-50 dark:bg-cyan-950/80 text-cyan-600 dark:text-cyan-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-layer-group"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.floors ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Hostel Living Levels</div>
                                </div>

                                <!-- 6. Rooms -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Rooms</span>
                                        <div class="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/80 text-amber-600 dark:text-amber-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-door-open"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.rooms ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Single & Shared Rooms</div>
                                </div>

                                <!-- 7. Beds -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Total Beds</span>
                                        <div class="w-8 h-8 rounded-lg bg-violet-50 dark:bg-violet-950/80 text-violet-600 dark:text-violet-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-bed"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.beds ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.kpi_grid?.hostels?.available_beds ?? 0) + ' Available'"></div>
                                </div>

                                <!-- 8. Students -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Students</span>
                                        <div class="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-user-graduate"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.students ?? '—'"></div>
                                    <div class="text-[10px] text-emerald-600 font-semibold mt-0.5" x-text="(executiveOverviewData?.institution_overview?.students_active ?? 0) + ' Active'"></div>
                                </div>

                                <!-- 9. System Accounts -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">User Accounts</span>
                                        <div class="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/80 text-rose-600 dark:text-rose-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-id-card-clip"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.users ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.institution_overview?.users_active ?? 0) + ' Active'"></div>
                                </div>

                                <!-- 10. Dashboards & Roles -->
                                <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation transition">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Dashboards</span>
                                        <div class="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/80 text-amber-600 dark:text-amber-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-gauge-high"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.dashboards ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.institution_overview?.stakeholders ?? 0) + ' Stakeholder Roles'"></div>
                                </div>
                            </div>'''

sec_b_new = '''                        <!-- SECTION B: INSTITUTIONAL OVERVIEW (10 PRIMARY METRIC CHIPS - CLICK TO EXPAND) -->
                        <!-- ============================================================ -->
                        <div id="sa01-section-b" class="space-y-3">
                            <div class="flex items-center justify-between">
                                <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center space-x-2">
                                    <i class="fa-solid fa-sitemap text-brand-600 dark:text-brand-400"></i>
                                    <span>Section B: Institutional Overview & Capacity Footprint</span>
                                </h3>
                                <span class="text-[11px] text-brand-600 dark:text-brand-400 font-mono font-semibold flex items-center space-x-1">
                                    <i class="fa-solid fa-arrow-pointer text-[10px]"></i>
                                    <span>Click any box to inspect full operational details</span>
                                </span>
                            </div>

                            <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
                                <!-- 1. Campuses -->
                                <div @click="openInstitutionalMetricDetail('campuses')" title="Click to view all campus details"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-blue-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-blue-600 transition-colors">Campuses</span>
                                        <div class="w-8 h-8 rounded-lg bg-blue-50 dark:bg-blue-950/80 text-blue-600 dark:text-blue-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-city"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.campuses ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">North & South Campuses</div>
                                    <div class="text-[9px] text-blue-600 dark:text-blue-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 2. Hostels -->
                                <div @click="openInstitutionalMetricDetail('hostels')" title="Click to view all hostel halls"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-indigo-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-indigo-600 transition-colors">Hostels</span>
                                        <div class="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-hotel"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.hostels ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Tagore, Sarojini, Teresa</div>
                                    <div class="text-[9px] text-indigo-600 dark:text-indigo-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 3. Buildings -->
                                <div @click="openInstitutionalMetricDetail('buildings')" title="Click to view residential blocks"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-emerald-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-emerald-600 transition-colors">Buildings</span>
                                        <div class="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-building"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.buildings ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Residential Blocks</div>
                                    <div class="text-[9px] text-emerald-600 dark:text-emerald-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 4. Departments -->
                                <div @click="openInstitutionalMetricDetail('departments')" title="Click to view all 17 functional divisions"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-purple-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-purple-600 transition-colors">Departments</span>
                                        <div class="w-8 h-8 rounded-lg bg-purple-50 dark:bg-purple-950/80 text-purple-600 dark:text-purple-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-sitemap"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.departments ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Functional Divisions</div>
                                    <div class="text-[9px] text-purple-600 dark:text-purple-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 5. Floors -->
                                <div @click="openInstitutionalMetricDetail('floors')" title="Click to view all floor levels"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-cyan-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-cyan-600 transition-colors">Floors</span>
                                        <div class="w-8 h-8 rounded-lg bg-cyan-50 dark:bg-cyan-950/80 text-cyan-600 dark:text-cyan-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-layer-group"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.floors ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Hostel Living Levels</div>
                                    <div class="text-[9px] text-cyan-600 dark:text-cyan-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 6. Rooms -->
                                <div @click="openInstitutionalMetricDetail('rooms')" title="Click to view complete room directory"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-amber-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-amber-600 transition-colors">Rooms</span>
                                        <div class="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/80 text-amber-600 dark:text-amber-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-door-open"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.rooms ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5">Single & Shared Rooms</div>
                                    <div class="text-[9px] text-amber-600 dark:text-amber-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 7. Beds -->
                                <div @click="openInstitutionalMetricDetail('beds')" title="Click to view bed allocation inventory"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-violet-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-violet-600 transition-colors">Total Beds</span>
                                        <div class="w-8 h-8 rounded-lg bg-violet-50 dark:bg-violet-950/80 text-violet-600 dark:text-violet-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-bed"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.beds ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.kpi_grid?.hostels?.available_beds ?? 0) + ' Available'"></div>
                                    <div class="text-[9px] text-violet-600 dark:text-violet-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 8. Students -->
                                <div @click="openInstitutionalMetricDetail('students')" title="Click to view resident student roster"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-emerald-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-emerald-600 transition-colors">Students</span>
                                        <div class="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-user-graduate"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.students ?? '—'"></div>
                                    <div class="text-[10px] text-emerald-600 font-semibold mt-0.5" x-text="(executiveOverviewData?.institution_overview?.students_active ?? 0) + ' Active'"></div>
                                    <div class="text-[9px] text-emerald-600 dark:text-emerald-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 9. System Accounts -->
                                <div @click="openInstitutionalMetricDetail('users')" title="Click to view user accounts & RBAC breakdown"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-rose-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-rose-600 transition-colors">User Accounts</span>
                                        <div class="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/80 text-rose-600 dark:text-rose-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-id-card-clip"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.users ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.institution_overview?.users_active ?? 0) + ' Active'"></div>
                                    <div class="text-[9px] text-rose-600 dark:text-rose-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>

                                <!-- 10. Dashboards & Roles -->
                                <div @click="openInstitutionalMetricDetail('dashboards')" title="Click to view all platform workspaces"
                                     class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs hover-card-elevation hover:border-amber-500/60 hover:scale-[1.02] active:scale-95 cursor-pointer transition select-none group">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 group-hover:text-amber-600 transition-colors">Dashboards</span>
                                        <div class="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/80 text-amber-600 dark:text-amber-400 flex items-center justify-center text-sm">
                                            <i class="fa-solid fa-gauge-high"></i>
                                        </div>
                                    </div>
                                    <div class="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-1" x-text="executiveOverviewData?.institution_overview?.dashboards ?? '—'"></div>
                                    <div class="text-[10px] text-slate-500 mt-0.5" x-text="(executiveOverviewData?.institution_overview?.stakeholders ?? 0) + ' Stakeholder Roles'"></div>
                                    <div class="text-[9px] text-amber-600 dark:text-amber-400 font-semibold mt-1 flex items-center justify-between">
                                        <span>Inspect Details</span>
                                        <i class="fa-solid fa-chevron-right text-[8px] transform group-hover:translate-x-0.5 transition-transform"></i>
                                    </div>
                                </div>
                            </div>'''

if sec_b_old in content:
    content = content.replace(sec_b_old, sec_b_new)
    print("FIX 1: Section B chips successfully replaced!")
else:
    print("FIX 1 WARNING: sec_b_old not found directly.")

# ==============================================================================
# FIX 2: Add Global Modals right before <header>
# (Section B Modal, Student Attendance History Modal, Incident Detail Modal,
#  and Root-Level Grievance Action Modals)
# ==============================================================================
header_marker = '            <!-- TOP NAVBAR (STRICTLY FIXED HEADER) -->'

global_modals = '''
    <!-- ============================================================ -->
    <!-- ROOT-LEVEL GLOBAL MODALS (CENTERED IN VIEWPORT)              -->
    <!-- ============================================================ -->

    <!-- SECTION B INSTITUTIONAL METRIC DETAIL MODAL -->
    <div x-show="institutionalMetricModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="institutionalMetricModalOpen = false">
        <div class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl max-w-4xl w-full p-6 space-y-4 max-h-[85vh] flex flex-col">
            <!-- Modal Header -->
            <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div class="flex items-center space-x-3">
                    <div class="w-10 h-10 rounded-2xl bg-brand-50 dark:bg-brand-950/80 flex items-center justify-center text-lg">
                        <i :class="'fa-solid ' + selectedInstitutionalMetric.icon"></i>
                    </div>
                    <div>
                        <div class="flex items-center space-x-2">
                            <h3 class="font-extrabold text-slate-900 dark:text-white text-base" x-text="selectedInstitutionalMetric.title"></h3>
                            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-brand-50 dark:bg-brand-950/80 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800" x-text="selectedInstitutionalMetric.count"></span>
                        </div>
                        <p class="text-xs text-slate-500 dark:text-slate-400" x-text="selectedInstitutionalMetric.subtitle"></p>
                    </div>
                </div>
                <button @click="institutionalMetricModalOpen = false" class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition">
                    <i class="fa-solid fa-xmark text-base"></i>
                </button>
            </div>

            <!-- Search and Filter Toolbar -->
            <div class="flex items-center justify-between gap-3">
                <div class="relative flex-1 max-w-xs">
                    <i class="fa-solid fa-magnifying-glass absolute left-3 top-2.5 text-slate-400 text-xs"></i>
                    <input type="text" x-model="institutionalMetricSearch" placeholder="Filter records in view..."
                           class="w-full pl-8 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-brand-500" />
                </div>
                <div class="text-[11px] text-slate-400 font-mono">
                    Showing <span class="font-bold text-slate-700 dark:text-slate-300" x-text="selectedInstitutionalMetric.rows.filter(r => !institutionalMetricSearch || r.some(cell => String(cell).toLowerCase().includes(institutionalMetricSearch.toLowerCase()))).length"></span> of <span x-text="selectedInstitutionalMetric.rows.length"></span> items
                </div>
            </div>

            <!-- Table Container -->
            <div class="overflow-y-auto flex-1 border border-slate-100 dark:border-slate-800 rounded-2xl">
                <table class="w-full text-left text-xs border-collapse">
                    <thead class="bg-slate-50 dark:bg-slate-800/80 text-slate-400 uppercase text-[10px] font-bold sticky top-0 backdrop-blur-xs">
                        <tr>
                            <template x-for="(h, idx) in selectedInstitutionalMetric.headers" :key="idx">
                                <th class="py-2.5 px-3.5" x-text="h"></th>
                            </template>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                        <template x-for="(row, rIdx) in selectedInstitutionalMetric.rows.filter(r => !institutionalMetricSearch || r.some(cell => String(cell).toLowerCase().includes(institutionalMetricSearch.toLowerCase())))" :key="rIdx">
                            <tr class="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition">
                                <template x-for="(cell, cIdx) in row" :key="cIdx">
                                    <td class="py-2.5 px-3.5" :class="cIdx === 0 ? 'font-bold text-slate-900 dark:text-white' : ''" x-text="cell"></td>
                                </template>
                            </tr>
                        </template>
                    </tbody>
                </table>
            </div>

            <!-- Modal Footer -->
            <div class="flex items-center justify-between pt-3 border-t border-slate-100 dark:border-slate-800">
                <span class="text-[11px] text-slate-400">Institutional Governance & Capacity Directory</span>
                <button @click="institutionalMetricModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-bold hover:bg-slate-200">
                    Close Details
                </button>
            </div>
        </div>
    </div>

    <!-- STUDENT CHRONOLOGICAL ATTENDANCE HISTORY TIMELINE MODAL -->
    <div x-show="studentAttendanceHistoryModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="studentAttendanceHistoryModalOpen = false">
        <div class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl max-w-2xl w-full p-6 space-y-4 max-h-[85vh] flex flex-col">
            <template x-if="selectedStudentAttendanceHistory">
                <div class="space-y-4 flex flex-col flex-1 overflow-hidden">
                    <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                        <div class="flex items-center space-x-3">
                            <div class="w-10 h-10 rounded-2xl bg-indigo-50 dark:bg-indigo-950 text-indigo-600 flex items-center justify-center text-lg">
                                <i class="fa-solid fa-clock-rotate-left"></i>
                            </div>
                            <div>
                                <h3 class="font-extrabold text-slate-900 dark:text-white text-base" x-text="selectedStudentAttendanceHistory.student_name"></h3>
                                <p class="text-xs text-slate-500 font-mono" x-text="selectedStudentAttendanceHistory.student_roll_no + ' · ' + (selectedStudentAttendanceHistory.hostel_name || 'Hostel') + ' Room ' + (selectedStudentAttendanceHistory.room_number || '-')"></p>
                            </div>
                        </div>
                        <button @click="studentAttendanceHistoryModalOpen = false" class="text-slate-400 hover:text-slate-600">
                            <i class="fa-solid fa-xmark text-base"></i>
                        </button>
                    </div>

                    <!-- KPI Badges -->
                    <div class="grid grid-cols-4 gap-2 text-center text-xs">
                        <div class="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                            <div class="text-[10px] text-slate-400 font-bold uppercase">Total Days</div>
                            <div class="font-black text-slate-900 dark:text-white text-sm" x-text="selectedStudentAttendanceHistory.total_days"></div>
                        </div>
                        <div class="p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800">
                            <div class="text-[10px] text-emerald-600 font-bold uppercase">Present</div>
                            <div class="font-black text-emerald-700 dark:text-emerald-300 text-sm" x-text="selectedStudentAttendanceHistory.present_days"></div>
                        </div>
                        <div class="p-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800">
                            <div class="text-[10px] text-rose-600 font-bold uppercase">Absent</div>
                            <div class="font-black text-rose-700 dark:text-rose-300 text-sm" x-text="selectedStudentAttendanceHistory.absent_days"></div>
                        </div>
                        <div class="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800">
                            <div class="text-[10px] text-amber-600 font-bold uppercase">On Leave</div>
                            <div class="font-black text-amber-700 dark:text-amber-300 text-sm" x-text="selectedStudentAttendanceHistory.on_leave_days"></div>
                        </div>
                    </div>

                    <!-- Chronological Timeline Table -->
                    <div class="overflow-y-auto flex-1 border border-slate-100 dark:border-slate-800 rounded-2xl">
                        <table class="w-full text-left text-xs">
                            <thead class="bg-slate-50 dark:bg-slate-800/80 text-slate-400 uppercase text-[10px] font-bold sticky top-0">
                                <tr>
                                    <th class="py-2.5 px-3">Date</th>
                                    <th class="py-2.5 px-3">Status</th>
                                    <th class="py-2.5 px-3">Remarks</th>
                                    <th class="py-2.5 px-3">Marked At</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                                <template x-if="studentAttendanceHistoryLoading">
                                    <tr>
                                        <td colspan="4" class="py-6 text-center text-slate-400">Loading chronological records...</td>
                                    </tr>
                                </template>
                                <template x-if="!studentAttendanceHistoryLoading && (!studentAttendanceHistoryTimeline || studentAttendanceHistoryTimeline.length === 0)">
                                    <tr>
                                        <td colspan="4" class="py-6 text-center text-slate-400">No individual date records found for this period.</td>
                                    </tr>
                                </template>
                                <template x-for="rec in studentAttendanceHistoryTimeline" :key="rec.id">
                                    <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                                        <td class="py-2.5 px-3 font-mono font-semibold" x-text="rec.date"></td>
                                        <td class="py-2.5 px-3">
                                            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase"
                                                  :class="rec.status === 'Present' ? 'bg-emerald-100 text-emerald-800' : (rec.status === 'Absent' ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800')"
                                                  x-text="rec.status"></span>
                                        </td>
                                        <td class="py-2.5 px-3 text-slate-500" x-text="rec.remarks || 'Normal Roll Call'"></td>
                                        <td class="py-2.5 px-3 font-mono text-[11px] text-slate-400" x-text="rec.marked_at ? rec.marked_at.substring(0, 16) : '-'"></td>
                                    </tr>
                                </template>
                            </tbody>
                        </table>
                    </div>

                    <div class="flex justify-end pt-2 border-t border-slate-100 dark:border-slate-800">
                        <button @click="studentAttendanceHistoryModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-bold hover:bg-slate-200">Close</button>
                    </div>
                </div>
            </template>
        </div>
    </div>

    <!-- SECURITY INCIDENT DOSSIER MODAL -->
    <div x-show="incidentDetailModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="incidentDetailModalOpen = false">
        <div class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl max-w-lg w-full p-6 space-y-4">
            <template x-if="selectedSecurityIncident">
                <div class="space-y-4 text-xs">
                    <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                        <div class="flex items-center space-x-2">
                            <span class="px-2.5 py-1 rounded-full font-mono text-[10px] font-bold bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300" x-text="selectedSecurityIncident.incident_number"></span>
                            <span class="px-2 py-0.5 rounded text-[10px] font-bold"
                                  :class="{
                                      'bg-emerald-100 text-emerald-800': selectedSecurityIncident.severity === 'Low',
                                      'bg-amber-100 text-amber-800': selectedSecurityIncident.severity === 'Medium',
                                      'bg-orange-100 text-orange-800': selectedSecurityIncident.severity === 'High',
                                      'bg-rose-100 text-rose-800': selectedSecurityIncident.severity === 'Critical'
                                  }" x-text="selectedSecurityIncident.severity"></span>
                        </div>
                        <button @click="incidentDetailModalOpen = false" class="text-slate-400 hover:text-slate-600"><i class="fa-solid fa-xmark"></i></button>
                    </div>
                    <div>
                        <h3 class="text-base font-extrabold text-slate-900 dark:text-white" x-text="selectedSecurityIncident.title"></h3>
                        <p class="text-[11px] text-slate-400" x-text="'Category: ' + selectedSecurityIncident.incident_category + ' • Logged at: ' + selectedSecurityIncident.incident_time"></p>
                    </div>
                    <div class="p-3 bg-slate-50 dark:bg-slate-800 rounded-2xl space-y-1">
                        <div class="text-[10px] font-bold uppercase text-slate-400">Specific Location</div>
                        <div class="font-semibold text-slate-800 dark:text-slate-200" x-text="selectedSecurityIncident.specific_location || 'Campus Perimeter'"></div>
                    </div>
                    <div class="p-3.5 bg-slate-50 dark:bg-slate-800 rounded-2xl space-y-1">
                        <div class="text-[10px] font-bold uppercase text-slate-400">Incident Narrative & Findings</div>
                        <div class="text-slate-700 dark:text-slate-300 leading-relaxed" x-text="selectedSecurityIncident.description"></div>
                    </div>
                    <div class="flex items-center justify-between p-3 rounded-2xl bg-indigo-50/50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900">
                        <span class="font-semibold text-slate-700 dark:text-slate-300">Resolution Status</span>
                        <span class="px-2.5 py-1 rounded-full text-[10px] font-black uppercase"
                              :class="selectedSecurityIncident.status === 'Resolved' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'"
                              x-text="selectedSecurityIncident.status"></span>
                    </div>
                    <div class="flex justify-end pt-2 border-t border-slate-100 dark:border-slate-800">
                        <button @click="incidentDetailModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-bold hover:bg-slate-200">Close Dossier</button>
                    </div>
                </div>
            </template>
        </div>
    </div>

    <!-- ROOT-LEVEL GRIEVANCE HEARING MODAL (GUARANTEED CENTER POSITIONING) -->
    <div x-show="hearingModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="hearingModalOpen = false">
        <div class="bg-white dark:bg-slate-900 rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <h3 class="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                    <i class="fa-solid fa-calendar-check text-purple-600"></i>
                    <span>Schedule Statutory Hearing / Inquiry</span>
                </h3>
                <button @click="hearingModalOpen = false" class="text-slate-400 hover:text-slate-600"><i class="fa-solid fa-xmark"></i></button>
            </div>
            <form @submit.prevent="handleScheduleHearing()" class="space-y-3 text-xs">
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Hearing Date</label>
                        <input type="date" x-model="hearingForm.hearing_date" required class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                    </div>
                    <div>
                        <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Hearing Time</label>
                        <input type="time" x-model="hearingForm.hearing_time" required class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                    </div>
                </div>
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Venue / Secure Conference Room</label>
                    <input type="text" x-model="hearingForm.venue_or_meeting_link" required placeholder="e.g. Chief Warden Office, Room 102" class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                </div>
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Inquiry Committee Members</label>
                    <input type="text" x-model="hearingForm.committee_members_summary" required placeholder="e.g. Chief Warden, DSW Representative, Student Rep" class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                </div>
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Preliminary Inquiry Agenda</label>
                    <textarea x-model="hearingForm.hearing_notes" rows="2" placeholder="Summons, examination of CCTV logs, witness confrontation..." class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"></textarea>
                </div>
                <div class="flex justify-end gap-2 pt-2">
                    <button type="button" @click="hearingModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 font-semibold">Cancel</button>
                    <button type="submit" class="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-bold">Summon Hearing</button>
                </div>
            </form>
        </div>
    </div>

    <!-- ROOT-LEVEL RECORD WITNESS STATEMENT MODAL -->
    <div x-show="witnessModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="witnessModalOpen = false">
        <div class="bg-white dark:bg-slate-900 rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <h3 class="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                    <i class="fa-solid fa-microphone text-slate-700"></i>
                    <span>Record Confidential Witness Deposition</span>
                </h3>
                <button @click="witnessModalOpen = false" class="text-slate-400 hover:text-slate-600"><i class="fa-solid fa-xmark"></i></button>
            </div>
            <form @submit.prevent="handleRecordWitnessStatement()" class="space-y-3 text-xs">
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Witness Name / Alias</label>
                        <input type="text" x-model="witnessForm.witness_name" required placeholder="e.g. Resident Witness A" class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                    </div>
                    <div>
                        <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Witness Role</label>
                        <input type="text" x-model="witnessForm.witness_role" required placeholder="e.g. Floor Neighbor / Floor Attendant" class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                    </div>
                </div>
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Testimony / Statement Transcript</label>
                    <textarea x-model="witnessForm.statement_transcript" required minlength="10" maxlength="2000" rows="4" placeholder="Record factual observations, times, corroborated events, physical evidence observed..." class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"></textarea>
                </div>
                <div class="flex justify-end gap-2 pt-2">
                    <button type="button" @click="witnessModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 font-semibold">Cancel</button>
                    <button type="submit" class="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-900 text-white font-bold">Record Statement</button>
                </div>
            </form>
        </div>
    </div>

    <!-- ROOT-LEVEL PROMULGATE ATR (ACTION TAKEN REPORT) MODAL -->
    <div x-show="atrModalOpen" x-cloak
         class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in"
         @click.self="atrModalOpen = false">
        <div class="bg-white dark:bg-slate-900 rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <h3 class="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                    <i class="fa-solid fa-file-signature text-emerald-600"></i>
                    <span>Conclude Case with Statutory ATR</span>
                </h3>
                <button @click="atrModalOpen = false" class="text-slate-400 hover:text-slate-600"><i class="fa-solid fa-xmark"></i></button>
            </div>
            <form @submit.prevent="handleConcludeATR()" class="space-y-3 text-xs">
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Disciplinary / Remedial Finding</label>
                    <select x-model="atrForm.findings" class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                        <option value="Substantiated_Sanctioned">Allegations Substantiated - Disciplinary Sanction Imposed</option>
                        <option value="Exonerated_FalseComplaint">Exonerated - Malicious / Unsubstantiated Complaint</option>
                        <option value="Mediated_MutualSettlement">Mediated Resolution - Restitution & Behavioral Bond</option>
                        <option value="Administrative_Resolved">Facility / Operational Rectification Complete</option>
                    </select>
                </div>
                <div>
                    <label class="block font-bold text-slate-700 dark:text-slate-300 mb-1">Action Summary & Institutional Sanctions</label>
                    <textarea x-model="atrForm.action_summary" required minlength="5" maxlength="1000" rows="3" placeholder="Specific disciplinary mandates, counseling orders, campus restrictions..." class="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"></textarea>
                </div>
                <div class="flex justify-end gap-2 pt-2">
                    <button type="button" @click="atrModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 font-semibold">Cancel</button>
                    <button type="submit" class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold">Promulgate ATR</button>
                </div>
            </form>
        </div>
    </div>
'''

if header_marker in content:
    content = content.replace(header_marker, global_modals + '\n' + header_marker)
    print("FIX 2: Global modals added before header successfully!")
else:
    print("FIX 2 WARNING: header_marker not found.")

# ==============================================================================
# FIX 3: Room Allocations Filter Banner & Hierarchical Hostel Bed Grid (Item 6 & 7)
# ==============================================================================
alloc_subtab_marker = '''                            <button type="button" @click="allocationSubTab = 'available'"'''

alloc_subtab_new = '''                            <button type="button" @click="allocationSubTab = 'hostel_grid'"
                                    :class="allocationSubTab === 'hostel_grid' ? 'bg-brand-600 text-white font-bold shadow-xs' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'"
                                    class="px-4 py-2 rounded-xl text-xs transition flex items-center space-x-2">
                                <i class="fa-solid fa-table-cells"></i>
                                <span>Hostel Bed Grid</span>
                            </button>
                            <button type="button" @click="allocationSubTab = 'available'"'''

if alloc_subtab_marker in content:
    content = content.replace(alloc_subtab_marker, alloc_subtab_new, 1)
    print("FIX 3A: Added Hostel Bed Grid subtab switcher button!")
else:
    print("FIX 3A WARNING: alloc_subtab_marker not found.")

# Add Filter banner and Bed Grid section before "1. LEADERSHIP ROOM OCCUPANCY DIRECTORY"
room_dir_marker = '''                    <!-- 1. LEADERSHIP ROOM OCCUPANCY DIRECTORY (Requirement 7) -->'''

bed_grid_section = '''                    <!-- SEARCH FILTER BANNER (For instant student selection) -->
                    <div x-show="studentSearchFilterActive" class="p-3.5 bg-brand-50 dark:bg-brand-950/40 border border-brand-200 dark:border-brand-800 rounded-2xl flex items-center justify-between text-xs animate-fade-in shadow-xs">
                        <div class="flex items-center space-x-2.5">
                            <div class="w-7 h-7 rounded-lg bg-brand-600 text-white flex items-center justify-center text-xs font-bold">
                                <i class="fa-solid fa-filter"></i>
                            </div>
                            <span class="text-slate-700 dark:text-slate-300">Showing filtered results for student: <strong class="text-brand-700 dark:text-brand-300 font-bold font-mono" x-text="studentSearchFilterActive"></strong></span>
                        </div>
                        <button @click="clearStudentSearchFilter()" class="px-3 py-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs flex items-center space-x-1.5 shadow-xs transition">
                            <i class="fa-solid fa-rotate-left"></i>
                            <span>Clear Filter / Show All</span>
                        </button>
                    </div>

                    <!-- 4. HIERARCHICAL HOSTEL BED GRID (Requirement 7) -->
                    <div x-show="allocationSubTab === 'hostel_grid'" class="space-y-6">
                        <!-- Hostel Selector Bar -->
                        <div class="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                            <div class="flex flex-wrap items-center gap-2">
                                <span class="text-xs font-bold text-slate-500 mr-2 uppercase tracking-wider">Select Facility:</span>
                                <button type="button" @click="hostelGridFilterHostel = 'all'"
                                        :class="hostelGridFilterHostel === 'all' ? 'bg-brand-600 text-white font-bold shadow-xs' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'"
                                        class="px-3 py-1.5 rounded-xl text-xs transition">All Hostels</button>
                                <button type="button" @click="hostelGridFilterHostel = 'tagore'"
                                        :class="hostelGridFilterHostel === 'tagore' ? 'bg-brand-600 text-white font-bold shadow-xs' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'"
                                        class="px-3 py-1.5 rounded-xl text-xs transition">Rabindranath Tagore Hostel</button>
                                <button type="button" @click="hostelGridFilterHostel = 'sarojini'"
                                        :class="hostelGridFilterHostel === 'sarojini' ? 'bg-brand-600 text-white font-bold shadow-xs' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'"
                                        class="px-3 py-1.5 rounded-xl text-xs transition">Sarojini Naidu Girls Hostel</button>
                                <button type="button" @click="hostelGridFilterHostel = 'teresa'"
                                        :class="hostelGridFilterHostel === 'teresa' ? 'bg-brand-600 text-white font-bold shadow-xs' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'"
                                        class="px-3 py-1.5 rounded-xl text-xs transition">Mother Teresa Girls Hostel</button>
                            </div>
                            <div class="flex items-center space-x-3 text-xs">
                                <span class="flex items-center space-x-1.5"><span class="w-3 h-3 rounded-full bg-emerald-500 inline-block"></span><span class="text-slate-600 dark:text-slate-400">Available Bed</span></span>
                                <span class="flex items-center space-x-1.5"><span class="w-3 h-3 rounded-full bg-blue-600 inline-block"></span><span class="text-slate-600 dark:text-slate-400">Allocated Bed</span></span>
                            </div>
                        </div>

                        <!-- Hierarchical Tree: Hostel -> Floor -> Room -> Beds -->
                        <div class="space-y-6">
                            <template x-for="hostel in getHostelBedGrid()" :key="hostel.name">
                                <div class="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm space-y-6">
                                    <div class="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                                        <div class="flex items-center space-x-3">
                                            <div class="w-9 h-9 rounded-xl bg-indigo-50 dark:bg-indigo-950 text-indigo-600 flex items-center justify-center font-bold">
                                                <i class="fa-solid fa-hotel"></i>
                                            </div>
                                            <h3 class="font-extrabold text-slate-900 dark:text-white text-base" x-text="hostel.name"></h3>
                                        </div>
                                    </div>

                                    <!-- Floors inside this Hostel -->
                                    <div class="space-y-5">
                                        <template x-for="floor in hostel.floors" :key="floor.name">
                                            <div class="space-y-3">
                                                <div class="flex items-center space-x-2 text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                                                    <i class="fa-solid fa-layer-group text-brand-600 text-xs"></i>
                                                    <span x-text="floor.name"></span>
                                                    <span class="text-slate-400 font-mono text-[10px]" x-text="'(' + floor.rooms.length + ' Rooms)'"></span>
                                                </div>

                                                <!-- Rooms Grid -->
                                                <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                                                    <template x-for="room in floor.rooms" :key="room.number">
                                                        <div class="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 space-y-3 hover:border-brand-500/50 transition">
                                                            <div class="flex items-center justify-between">
                                                                <div class="flex items-center space-x-1.5">
                                                                    <i class="fa-solid fa-door-closed text-slate-400 text-xs"></i>
                                                                    <span class="font-bold text-slate-900 dark:text-white text-xs" x-text="'Room ' + room.number"></span>
                                                                </div>
                                                                <span class="px-2 py-0.5 rounded-full text-[10px] font-bold"
                                                                      :class="room.isFullyOccupied ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300' : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'"
                                                                      x-text="room.occupiedBeds + '/' + room.totalBeds + ' Occupied'"></span>
                                                            </div>

                                                            <!-- Beds List in this Room -->
                                                            <div class="space-y-1.5">
                                                                <template x-for="bed in room.beds" :key="bed.bed_number">
                                                                    <div class="p-2 rounded-xl text-xs flex items-center justify-between transition"
                                                                         :class="bed.is_allocated ? 'bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-900 cursor-pointer hover:bg-blue-100' : 'bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-900'"
                                                                         @click="bed.is_allocated && bed.full_allocation ? viewSlip(bed.full_allocation.id) : null"
                                                                         :title="bed.is_allocated ? 'Click to inspect allotment slip & resident details' : 'Available for allotment'">
                                                                        <div class="flex items-center space-x-2 truncate">
                                                                            <span class="font-bold font-mono text-[10px]" :class="bed.is_allocated ? 'text-blue-700 dark:text-blue-300' : 'text-emerald-700 dark:text-emerald-300'" x-text="'Bed ' + bed.bed_number"></span>
                                                                            <span class="truncate font-medium text-slate-800 dark:text-slate-200 text-[11px]" x-text="bed.is_allocated ? bed.student_name : 'Available'"></span>
                                                                        </div>
                                                                        <span class="text-[10px] font-bold font-mono" :class="bed.is_allocated ? 'text-blue-600' : 'text-emerald-600'">
                                                                            <span x-show="bed.is_allocated" x-text="bed.student_enrollment"></span>
                                                                            <i x-show="!bed.is_allocated" class="fa-solid fa-check text-xs"></i>
                                                                        </span>
                                                                    </div>
                                                                </template>
                                                            </div>
                                                        </div>
                                                    </template>
                                                </div>
                                            </div>
                                        </template>
                                    </div>
                                </div>
                            </template>
                        </div>
                    </div>
'''

if room_dir_marker in content:
    content = content.replace(room_dir_marker, bed_grid_section + '\n' + room_dir_marker)
    print("FIX 3B: Added Hierarchical Hostel Bed Grid & Search Filter Banner!")
else:
    print("FIX 3B WARNING: room_dir_marker not found.")

# ==============================================================================
# FIX 4: Attendance Roster Table Grouped by Hostel & On Leave Lock (Item 8)
# ==============================================================================
att_table_old = '''                            <!-- Student Roster Table -->
                            <div class="overflow-x-auto">
                                <table class="w-full text-left text-xs">
                                    <thead class="bg-slate-50 dark:bg-slate-800/50 text-slate-400 font-semibold uppercase text-[10px]">
                                        <tr>
                                            <th class="py-2.5 px-3">Student</th>
                                            <th class="py-2.5 px-3">Roll No</th>
                                            <th class="py-2.5 px-3">Room / Bed</th>
                                            <th class="py-2.5 px-3">Status</th>
                                            <th class="py-2.5 px-3">Remarks</th>
                                            <th class="py-2.5 px-3">Recorded State</th>
                                        </tr>
                                    </thead>
                                    <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                                        <template x-if="attendanceMarkingStudents.length === 0">
                                            <tr>
                                                <td colspan="6" class="py-6 text-center text-slate-400">No active resident students loaded. Click "Load Resident Roster".</td>
                                            </tr>
                                        </template>
                                        <template x-for="st in attendanceMarkingStudents" :key="st.student_id">
                                            <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                                                <td class="py-2.5 px-3 font-bold text-slate-900 dark:text-white" x-text="st.student_name"></td>
                                                <td class="py-2.5 px-3 font-mono text-slate-500" x-text="st.roll_no"></td>
                                                <td class="py-2.5 px-3">
                                                    <span class="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold"
                                                          x-text="'Room ' + (st.room_number || '-') + ' (' + (st.bed_code || '-') + ')'"></span>
                                                </td>
                                                <td class="py-2.5 px-3">
                                                    <select x-model="st.status" class="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 py-1 px-2 font-bold focus:outline-none"
                                                            :class="st.status === 'Present' ? 'text-emerald-600' : (st.status === 'Absent' ? 'text-rose-600' : 'text-amber-600')">
                                                        <option value="Present">Present</option>
                                                        <option value="Absent">Absent</option>
                                                        <option value="On Leave">On Leave</option>
                                                        <option value="Late">Late</option>
                                                        <option value="Not Marked">Not Marked</option>
                                                    </select>
                                                </td>
                                                <td class="py-2.5 px-3">
                                                    <input type="text" x-model="st.remarks" placeholder="Optional notes"
                                                           class="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1 w-full max-w-xs focus:outline-none" />
                                                </td>
                                                <td class="py-2.5 px-3">
                                                    <span x-show="st.is_already_marked" class="text-[10px] px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold">Marked</span>
                                                    <span x-show="!st.is_already_marked && st.is_on_leave" class="text-[10px] px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold">Approved Leave</span>
                                                    <span x-show="!st.is_already_marked && !st.is_on_leave" class="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-500 font-semibold">Pending</span>
                                                </td>
                                            </tr>
                                        </template>
                                    </tbody>
                                </table>
                            </div>'''

att_table_new = '''                            <!-- Student Roster Table Grouped by Hostel (Item 8) -->
                            <div class="overflow-x-auto space-y-6">
                                <div x-show="!attendanceMarkingStudents || attendanceMarkingStudents.length === 0"
                                     class="py-12 text-center text-slate-400 bg-slate-50 dark:bg-slate-800/40 rounded-2xl border border-dashed border-slate-200 dark:border-slate-700">
                                    <i class="fa-solid fa-clipboard-user text-3xl mb-2 text-slate-300"></i>
                                    <p>No active resident students loaded. Click "Load Resident Roster" above.</p>
                                </div>

                                <template x-for="group in getHostelMarkingGroups()" :key="group.name">
                                    <div class="border border-slate-200 dark:border-slate-800 rounded-2xl overflow-hidden shadow-xs">
                                        <!-- Sticky Hostel Header -->
                                        <div class="bg-slate-100 dark:bg-slate-800/90 px-4 py-2.5 flex items-center justify-between border-b border-slate-200 dark:border-slate-700">
                                            <div class="flex items-center space-x-2">
                                                <i class="fa-solid fa-hotel text-brand-600 text-xs"></i>
                                                <span class="font-extrabold text-slate-900 dark:text-white text-xs" x-text="group.name"></span>
                                            </div>
                                            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-white dark:bg-slate-900 text-brand-600 dark:text-brand-300 border border-slate-200 dark:border-slate-700"
                                                  x-text="group.students.length + ' Residents'"></span>
                                        </div>

                                        <table class="w-full text-left text-xs">
                                            <thead class="bg-slate-50 dark:bg-slate-800/50 text-slate-400 font-semibold uppercase text-[10px]">
                                                <tr>
                                                    <th class="py-2.5 px-3">Student Name</th>
                                                    <th class="py-2.5 px-3">Roll No</th>
                                                    <th class="py-2.5 px-3">Room / Bed</th>
                                                    <th class="py-2.5 px-3">Attendance Marking (3 Options)</th>
                                                    <th class="py-2.5 px-3">Remarks</th>
                                                    <th class="py-2.5 px-3">Status State</th>
                                                </tr>
                                            </thead>
                                            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                                                <template x-for="(st, sIdx) in group.students" :key="st.student_id || sIdx">
                                                    <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition">
                                                        <td class="py-2.5 px-3 font-bold text-slate-900 dark:text-white" x-text="st.student_name"></td>
                                                        <td class="py-2.5 px-3 font-mono text-slate-500" x-text="st.roll_no"></td>
                                                        <td class="py-2.5 px-3">
                                                            <span class="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold text-[11px]"
                                                                  x-text="'Room ' + (st.room_number || '-') + ' (' + (st.bed_code || '-') + ')'"></span>
                                                        </td>
                                                        <td class="py-2.5 px-3">
                                                            <!-- Case 1: Student is on approved leave (LOCKED) -->
                                                            <template x-if="st.is_on_leave">
                                                                <span class="px-3 py-1 rounded-xl bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 font-bold text-[11px] inline-flex items-center space-x-1.5 border border-amber-300 dark:border-amber-800">
                                                                    <i class="fa-solid fa-umbrella-beach text-xs"></i>
                                                                    <span>On Approved Leave (Locked)</span>
                                                                </span>
                                                            </template>
                                                            <!-- Case 2: Regular student with 3 Radio options: Not Marked, Present, Absent -->
                                                            <template x-if="!st.is_on_leave">
                                                                <div class="flex items-center space-x-2 text-xs">
                                                                    <label class="inline-flex items-center space-x-1 cursor-pointer px-2 py-1 rounded-lg border text-[11px] font-semibold transition"
                                                                           :class="st.status === 'Not Marked' ? 'bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-white border-slate-400' : 'border-slate-200 dark:border-slate-700 text-slate-500'">
                                                                        <input type="radio" :name="'att_' + st.student_id" value="Not Marked" x-model="st.status" class="text-slate-600 focus:ring-0">
                                                                        <span>Not Marked</span>
                                                                    </label>
                                                                    <label class="inline-flex items-center space-x-1 cursor-pointer px-2 py-1 rounded-lg border text-[11px] font-semibold transition"
                                                                           :class="st.status === 'Present' ? 'bg-emerald-100 dark:bg-emerald-950/80 text-emerald-800 dark:text-emerald-300 border-emerald-400' : 'border-slate-200 dark:border-slate-700 text-slate-500'">
                                                                        <input type="radio" :name="'att_' + st.student_id" value="Present" x-model="st.status" class="text-emerald-600 focus:ring-0">
                                                                        <span>Present</span>
                                                                    </label>
                                                                    <label class="inline-flex items-center space-x-1 cursor-pointer px-2 py-1 rounded-lg border text-[11px] font-semibold transition"
                                                                           :class="st.status === 'Absent' ? 'bg-rose-100 dark:bg-rose-950/80 text-rose-800 dark:text-rose-300 border-rose-400' : 'border-slate-200 dark:border-slate-700 text-slate-500'">
                                                                        <input type="radio" :name="'att_' + st.student_id" value="Absent" x-model="st.status" class="text-rose-600 focus:ring-0">
                                                                        <span>Absent</span>
                                                                    </label>
                                                                </div>
                                                            </template>
                                                        </td>
                                                        <td class="py-2.5 px-3">
                                                            <input type="text" x-model="st.remarks" placeholder="Optional notes"
                                                                   class="text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1 w-full max-w-xs focus:outline-none" />
                                                        </td>
                                                        <td class="py-2.5 px-3">
                                                            <span x-show="st.is_already_marked" class="text-[10px] px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold">Marked</span>
                                                            <span x-show="!st.is_already_marked && st.is_on_leave" class="text-[10px] px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold">Approved Leave</span>
                                                            <span x-show="!st.is_already_marked && !st.is_on_leave" class="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-500 font-semibold">Pending</span>
                                                        </td>
                                                    </tr>
                                                </template>
                                            </tbody>
                                        </table>
                                    </div>
                                </template>
                            </div>'''

if att_table_old in content:
    content = content.replace(att_table_old, att_table_new, 1)
    print("FIX 4: Grouped Attendance Table by Hostel with 3 radio options & On Leave Lock applied!")
else:
    print("FIX 4 WARNING: att_table_old not found directly.")

# ==============================================================================
# FIX 5: Attendance Reports Clickable Student Rows (Item 9)
# ==============================================================================
rep_row_old = '''                                        <template x-for="item in (attendanceReportData ? attendanceReportData.student_reports : [])" :key="item.student_id">
                                            <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/40">'''

rep_row_new = '''                                        <template x-for="item in (attendanceReportData ? attendanceReportData.student_reports : [])" :key="item.student_id">
                                            <tr @click="openStudentAttendanceHistoryModal(item)"
                                                title="Click to view chronological attendance history"
                                                class="hover:bg-brand-50/60 dark:hover:bg-brand-950/40 cursor-pointer transition">'''

if rep_row_old in content:
    content = content.replace(rep_row_old, rep_row_new, 1)
    print("FIX 5: Made attendance report rows clickable for history modal!")
else:
    print("FIX 5 WARNING: rep_row_old not found.")

# ==============================================================================
# FIX 6: Leave Details Modal Approve/Reject Buttons & Hide New Application (Item 10)
# ==============================================================================
leave_close_btn_old = '''                        <div class="flex items-center justify-end space-x-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                            <button @click="leaveDetailModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold hover:bg-slate-200">Close</button>
                        </div>'''

leave_close_btn_new = '''                        <div class="flex items-center justify-between pt-3 border-t border-slate-100 dark:border-slate-800">
                            <template x-if="selectedLeave && (selectedLeave.status === 'Submitted' || selectedLeave.status === 'Pending') && ['warden', 'assistant_warden', 'super_admin', 'institutional_admin', 'hostel_admin'].includes(activeRoleView)">
                                <div class="flex items-center space-x-2">
                                    <button type="button" @click="handleApproveLeave(selectedLeave.id)"
                                            class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-xs flex items-center space-x-1.5 transition">
                                        <i class="fa-solid fa-check"></i>
                                        <span>Approve Leave</span>
                                    </button>
                                    <button type="button" @click="leaveRejectTargetId = selectedLeave.id; leaveRejectReason = ''; leaveRejectModalOpen = true"
                                            class="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold shadow-xs flex items-center space-x-1.5 transition">
                                        <i class="fa-solid fa-xmark"></i>
                                        <span>Reject Leave</span>
                                    </button>
                                </div>
                            </template>
                            <div x-show="!selectedLeave || (selectedLeave.status !== 'Submitted' && selectedLeave.status !== 'Pending') || !['warden', 'assistant_warden', 'super_admin', 'institutional_admin', 'hostel_admin'].includes(activeRoleView)"></div>
                            <button @click="leaveDetailModalOpen = false" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold hover:bg-slate-200">Close</button>
                        </div>'''

if leave_close_btn_old in content:
    content = content.replace(leave_close_btn_old, leave_close_btn_new, 1)
    print("FIX 6A: Added Approve and Reject buttons to Leave Details modal!")
else:
    print("FIX 6A WARNING: leave_close_btn_old not found.")

# Hide New Application button in Leaves section for Admin roles
new_app_btn_old = '''                                <button @click="leaveSubTab = 'apply'" class="px-4 py-2 rounded-xl bg-brand-600 text-white text-xs font-bold hover:bg-brand-700 shadow-xs">
                                    <i class="fa-solid fa-plus mr-1"></i>New Application
                                </button>'''

new_app_btn_new = '''                                <button x-show="!['super_admin', 'institutional_admin'].includes(activeRoleView)"
                                        @click="leaveSubTab = 'apply'" class="px-4 py-2 rounded-xl bg-brand-600 text-white text-xs font-bold hover:bg-brand-700 shadow-xs">
                                    <i class="fa-solid fa-plus mr-1"></i>New Application
                                </button>'''

if new_app_btn_old in content:
    content = content.replace(new_app_btn_old, new_app_btn_new, 1)
    print("FIX 6B: Hid New Application button for Super Admin & Institutional Admin!")
else:
    print("FIX 6B WARNING: new_app_btn_old not found.")

# ==============================================================================
# FIX 7: Security Incidents Clickable Rows & Emergency Broadcast Hostel Selector (Item 11)
# ==============================================================================
inc_row_old = '''                                        <template x-for="inc in securityIncidentsList" :key="inc.id">
                                            <tr class="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">'''

inc_row_new = '''                                        <template x-for="inc in securityIncidentsList" :key="inc.id">
                                            <tr @click="openSecurityIncidentDetail(inc)"
                                                title="Click to view full security incident dossier"
                                                class="hover:bg-indigo-50/50 dark:hover:bg-indigo-950/40 cursor-pointer transition-colors">'''

if inc_row_old in content:
    content = content.replace(inc_row_old, inc_row_new, 1)
    print("FIX 7A: Made Security Incident rows clickable for dossier modal!")
else:
    print("FIX 7A WARNING: inc_row_old not found.")

# Emergency Broadcast Target Scope Hostel Selector
broadcast_scope_old = '''                                <div>
                                    <label class="block font-semibold mb-1 text-slate-700 dark:text-slate-300">Target Scope</label>
                                    <select x-model="newEmergencyBroadcast.target_scope" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800">
                                        <option value="Campus_Wide">Entire Campus</option>
                                        <option value="Hostel_Specific">Hostel Specific</option>
                                    </select>
                                </div>'''

broadcast_scope_new = '''                                <div>
                                    <label class="block font-semibold mb-1 text-slate-700 dark:text-slate-300">Target Scope</label>
                                    <select x-model="newEmergencyBroadcast.target_scope" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800">
                                        <option value="Campus_Wide">Entire Campus</option>
                                        <option value="Hostel_Specific">Hostel Specific</option>
                                    </select>
                                </div>
                            </div>
                            <div x-show="newEmergencyBroadcast.target_scope === 'Hostel_Specific'" class="animate-fade-in">
                                <label class="block font-semibold mb-1 text-slate-700 dark:text-slate-300">Designated Hostel Facility <span class="text-rose-500">*</span></label>
                                <select x-model="newEmergencyBroadcast.target_hostel_id" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800">
                                    <option value="1">Rabindranath Tagore Hostel (Boys)</option>
                                    <option value="2">Sarojini Naidu Girls Hostel</option>
                                    <option value="3">Mother Teresa Girls Hostel</option>
                                </select>'''

if broadcast_scope_old in content:
    content = content.replace(broadcast_scope_old, broadcast_scope_new, 1)
    print("FIX 7B: Added Hostel dropdown selector for Hostel Specific broadcasts!")
else:
    print("FIX 7B WARNING: broadcast_scope_old not found.")

# Save modified content
with open('frontend/index.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Saved frontend/index.html! New length:", len(content))
