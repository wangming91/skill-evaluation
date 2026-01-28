"""Skill Evaluator Web Interface - MVP."""
import streamlit as st
from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.engine import SkillEvaluationEngine
from core.history_tracker import HistoryTracker
from core.cache.cache_manager import CacheManager


def main():
    st.set_page_config(
        page_title="Skill Evaluator",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.title("🎯 Skill Evaluator")
    st.markdown("AI驱动的技能质量评估工具")

    with st.sidebar:
        st.header("配置选项")

        st.subheader("评估设置")
        use_llm = st.checkbox("启用LLM评估", value=True)
        use_cache = st.checkbox("使用缓存", value=True)
        enable_parallel = st.checkbox("并行规则执行", value=False)

        st.subheader("显示设置")
        output_format = st.selectbox(
            "输出格式",
            ["table", "markdown", "json"],
            index=0
        )

        show_details = st.checkbox("显示详细结果", value=False)

        st.divider()

        st.subheader("关于")
        st.info("""
        **Skill Evaluator** 是一个AI驱动的技能质量评估工具。

        **功能:**
        - 🤖 混合评分机制（60%规则 + 40%LLM）
        - 📊 6个评估维度
        - 📈 历史追踪和趋势分析
        - 🔧 自动修复建议
        - 🚀 并行评估加速
        """)

        st.markdown("---")
        st.markdown("**版本**: 0.1.0-alpha")
        st.markdown("**状态**: MVP")

    st.divider()

    page = st.radio(
        "选择功能",
        ["📊 单个评估", "📋 批量评估", "📈 历史追踪", "⚖️ 技能对比"],
        label_visibility="collapsed"
    )

    if page == "📊 单个评估":
        st.header("📊 单个技能评估")

        skill_path_input = st.text_input(
            "技能路径",
            placeholder="path/to/your/skill",
            help="输入包含SKILL.md的目录路径"
        )

        file_upload = st.file_uploader(
            "或上传SKILL.md文件",
            type=['.md', '.zip'],
            help="上传单个MD文件或包含技能的ZIP文件"
        )

        st.info("提示: 也可以直接拖放文件到这里")

        if st.button("🚀 开始评估", type="primary", use_container_width=True):
            if skill_path_input:
                skill_path = skill_path_input
                with st.spinner(f"正在评估 {skill_path}..."):
                    engine = SkillEvaluationEngine(
                        use_llm=use_llm
                    )
                    result = engine.evaluate_skill(
                        skill_path,
                        use_cache=use_cache,
                        parallel=enable_parallel
                    )

                display_evaluation_result(result, show_details)

                history = HistoryTracker()
                history.save_evaluation(skill_path, result)

                st.success("✅ 评估完成！")

            elif file_upload:
                with st.spinner("正在处理文件..."):
                    st.info("文件上传功能需要额外处理")
                    st.warning("请先使用本地路径进行评估")

    elif page == "📋 批量评估":
        st.header("📋 批量技能评估")

        skills_dir_input = st.text_input(
            "技能目录",
            placeholder="path/to/skills/directory",
            help="输入包含多个技能的目录"
        )

        st.info("该目录下的所有包含SKILL.md的子目录将被评估")

        if st.button("🚀 开始批量评估", type="primary", use_container_width=True):
            if skills_dir_input:
                skills_dir = Path(skills_dir_input)

                if not skills_dir.exists():
                    st.error(f"❌ 目录不存在: {skills_dir_input}")
                    return

                skill_dirs = [
                    d for d in skills_dir.iterdir()
                    if d.is_dir() and (d / "SKILL.md").exists()
                ]

                if not skill_dirs:
                    st.warning("⚠️ 未找到任何技能目录")
                    return

                st.info(f"找到 {len(skill_dirs)} 个技能")

                results = []
                progress_bar = st.progress(0, text="评估进度")

                for i, skill_dir in enumerate(skill_dirs):
                    engine = SkillEvaluationEngine(use_llm=use_llm)
                    result = engine.evaluate_skill(
                        str(skill_dir),
                        use_cache=use_cache
                    )
                    results.append(result)

                    history = HistoryTracker()
                    history.save_evaluation(str(skill_dir), result)

                    progress = (i + 1) / len(skill_dirs)
                    progress_bar.progress(progress, text=f"已评估 {i+1}/{len(skill_dirs)}")

                progress_bar.empty()

                display_batch_results(results, show_details)

                st.success(f"✅ 批量评估完成！共评估 {len(results)} 个技能")

    elif page == "📈 历史追踪":
        st.header("📈 评估历史追踪")

        skill_path_input = st.text_input(
            "技能路径",
            placeholder="path/to/your/skill",
            help="输入要查看历史的技能路径"
        )

        show_trend = st.checkbox("显示趋势分析", value=True)

        if st.button("🔍 查看历史", type="primary", use_container_width=True):
            if skill_path_input:
                tracker = HistoryTracker()
                skill_name = Path(skill_path_input).name

                history = tracker.get_history(skill_name)

                if not history:
                    st.warning("⚠️ 未找到该技能的评估历史")
                    return

                st.info(f"找到 {len(history)} 次评估记录")

                if show_trend:
                    trend = tracker.get_trend(skill_name)

                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric(
                            "首次评估",
                            f"{trend['first_score']}/100",
                            delta_color="off"
                        )

                    with col2:
                        st.metric(
                            "最新评估",
                            f"{trend['last_score']}/100",
                            delta=f"{trend['improvement']:+.1f}",
                            delta_color="normal" if trend['improvement'] >= 0 else "inverse"
                        )

                    with col3:
                        st.metric(
                            "改进率",
                            f"{trend.get('change_percent', 0):+.1f}%",
                            delta_color="off"
                        )

                    st.markdown("---")

                    if trend['trend'] == 'improving':
                        st.success(f"📈 趋势: 质量在持续提升")
                    elif trend['trend'] == 'declining':
                        st.error(f"📉 趋势: 质量在下降")
                    else:
                        st.info(f"➡️ 趋势: 质量稳定")

                st.markdown("---")
                st.subheader("历史记录")

                for i, eval_result in enumerate(history[-10:], 1):
                    timestamp = eval_result.get('timestamp', 0)
                    from datetime import datetime
                    date_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")

                    with st.expander(f"评估 #{len(history) - i + 1} - {date_str}"):
                        score = eval_result.get('total_score', 0)
                        grade = eval_result.get('grade', 'N/A')

                        col1, col2 = st.columns(2)

                        with col1:
                            st.metric("分数", f"{score}/100")
                            st.write(f"**等级**: {grade}")

                        with col2:
                            dim_scores = eval_result.get('dimension_scores', {})
                            for dim, data in dim_scores.items():
                                st.write(f"• {dim.replace('_', ' ').title()}: {data.get('score', 0)}/100")

    elif page == "⚖️ 技能对比":
        st.header("⚖️ 技能对比")

        col1, col2 = st.columns(2)

        with col1:
            skill1_path = st.text_input(
                "技能1路径",
                placeholder="path/to/skill1",
                key="skill1"
            )

        with col2:
            skill2_path = st.text_input(
                "技能2路径",
                placeholder="path/to/skill2",
                key="skill2"
            )

        st.info("对比两个技能的评估结果，识别差异和改进机会")

        if st.button("⚖️ 开始对比", type="primary", use_container_width=True):
            if skill1_path and skill2_path:
                engine = SkillEvaluationEngine(use_llm=False)

                with st.spinner("正在评估技能1..."):
                    result1 = engine.evaluate_skill(skill1_path, use_cache=False)

                with st.spinner("正在评估技能2..."):
                    result2 = engine.evaluate_skill(skill2_path, use_cache=False)

                display_comparison(result1, result2)
                st.success("✅ 对比完成！")


def display_evaluation_result(result: dict, show_details: bool):
    st.subheader("📊 评估结果")

    total_score = result.get('total_score', 0)
    grade = result.get('grade', 'N/A')
    skill_name = result.get('skill_name', 'Unknown')

    col1, col2, col3 = st.columns(3)

    with col1:
        score_color = "normal" if total_score >= 70 else "inverse"
        st.metric(
            "总分",
            f"{total_score}/100",
            delta=f"{grade}",
            delta_color=score_color
        )

    with col2:
        st.metric("技能名称", skill_name, delta_color="off")

    with col3:
        st.metric("评估时间", "N/A", delta_color="off")

    st.markdown("---")

    dim_scores = result.get('dimension_scores', {})

    for dim, data in dim_scores.items():
        score = data.get('score', 0)
        weight = data.get('weight', 0)
        weighted_score = score * weight

        status_color = "normal" if score >= 70 else "inverse"

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**{dim.replace('_', ' ').title()}**")
            st.metric(
                "分数",
                f"{score}/100",
                delta=f"权重 {weight*100:.0f}%",
                delta_color=status_color
            )

        with col2:
            pass_rate = 0
            results = data.get('results', [])
            if results:
                passed = sum(1 for r in results if r.get('passed', False))
                pass_rate = (passed / len(results) * 100) if results else 0

            st.metric(
                "通过率",
                f"{pass_rate:.0f}%",
                delta=f"加权分 {weighted_score:.1f}",
                delta_color="off"
            )

    if show_details:
        st.markdown("---")
        st.subheader("📝 详细结果")

        for dim, data in dim_scores.items():
            with st.expander(f"{dim.replace('_', ' ').title()} - 详细信息"):
                results = data.get('results', [])

                for rule in results:
                    rule_name = rule.get('rule_name', 'Unknown')
                    rule_score = rule.get('score', 0)
                    passed = rule.get('passed', False)
                    severity = rule.get('severity', 'unknown')

                    status = "✅" if passed else "❌"

                    st.write(f"**{status} {rule_name}**")
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("分数", f"{rule_score}/100")

                    with col2:
                        st.write(f"严重度: {severity}")

                    with col3:
                        if not passed and rule.get('issues'):
                            st.error("\n".join(rule.get('issues', [])))

                        if rule.get('suggestions'):
                            st.info("\n".join(rule.get('suggestions', [])))


def display_batch_results(results: list, show_details: bool):
    st.subheader("📊 批量评估结果")

    if not results:
        st.warning("⚠️ 没有评估结果")
        return

    df_data = []
    for result in results:
        df_data.append({
            '技能名称': result.get('skill_name', 'Unknown'),
            '总分': result.get('total_score', 0),
            '等级': result.get('grade', 'N/A'),
            '路径': result.get('skill_path', '')
        })

    st.dataframe(
        df_data,
        column_config={
            '技能名称': st.column_config.TextColumn('技能名称', width='medium'),
            '总分': st.column_config.ProgressColumn('总分', format='%d', min_value=0, max_value=100),
            '等级': st.column_config.TextColumn('等级', width='small'),
            '路径': st.column_config.TextColumn('路径', width='large')
        }
    )

    avg_score = sum(r.get('total_score', 0) for r in results) / len(results)
    passing = sum(1 for r in results if r.get('total_score', 0) >= 70)

    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("评估总数", len(results))

    with col2:
        st.metric("平均分数", f"{avg_score:.1f}/100")

    with col3:
        st.metric("通过率", f"{passing}/{len(results)}")

    if show_details:
        st.markdown("---")
        st.subheader("详细结果")

        for i, result in enumerate(results):
            with st.expander(f"{i+1}. {result.get('skill_name', 'Unknown')} - {result.get('grade', 'N/A')}"):
                display_evaluation_result(result, show_details=True)


def display_comparison(result1: dict, result2: dict):
    st.subheader("⚖️ 对比结果")

    skill1_name = result1.get('skill_name', 'Unknown')
    skill2_name = result2.get('skill_name', 'Unknown')

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            f"{skill1_name} 分数",
            f"{result1.get('total_score', 0)}/100",
            delta_color="off"
        )

    with col2:
        st.metric(
            f"{skill2_name} 分数",
            f"{result2.get('total_score', 0)}/100",
            delta=f"{result2.get('total_score', 0) - result1.get('total_score', 0):+.1f}",
            delta_color="normal" if result2.get('total_score', 0) >= result1.get('total_score', 0) else "inverse"
        )

    st.markdown("---")

    dims1 = result1.get('dimension_scores', {})
    dims2 = result2.get('dimension_scores', {})

    comparison_data = []
    for dim in set(list(dims1.keys()) + list(dims2.keys())):
        score1 = dims1.get(dim, {}).get('score', 0)
        score2 = dims2.get(dim, {}).get('score', 0)
        change = score2 - score1

        comparison_data.append({
            '维度': dim.replace('_', ' ').title(),
            f'{skill1_name}': score1,
            f'{skill2_name}': score2,
            '差异': change
        })

    st.dataframe(
        comparison_data,
        column_config={
            '维度': st.column_config.TextColumn('维度'),
            f'{skill1_name}': st.column_config.NumberColumn(f'{skill1_name}', format='%d'),
            f'{skill2_name}': st.column_config.NumberColumn(f'{skill2_name}', format='%d'),
            '差异': st.column_config.NumberColumn('差异', format='%+.1f')
        }
    )

    st.markdown("---")
    st.subheader("维度分析")

    best_dims = []
    worst_dims = []

    for dim, data in comparison_data:
        if data['差异'] > 10:
            best_dims.append(dim)
        elif data['差异'] < -10:
            worst_dims.append(dim)

    col1, col2 = st.columns(2)

    with col1:
        if best_dims:
            st.success(f"✅ {skill2_name} 在以下维度表现更好: {', '.join(best_dims)}")

    with col2:
        if worst_dims:
            st.error(f"❌ {skill1_name} 在以下维度需要改进: {', '.join(worst_dims)}")


if __name__ == '__main__':
    main()
