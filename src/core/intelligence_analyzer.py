"""
Intelligence Analyzer

This module implements the core Intelligence Analyzer class that orchestrates
advanced research projects with cross-validation and bias detection.
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from ..evaluation.metrics import MetricsCalculator
from ..graph.graph import DynamicKnowledgeGraph
from ..core.moe_orchestrator import MoEOrchestrator
from ..storage.persona_store import PersonaStore


class ResearchDomain(Enum):
    """Research domain classification."""
    THREAT_ANALYSIS = "threat_analysis"
    MARKET_INTELLIGENCE = "market_intelligence"
    POLICY_RESEARCH = "policy_research"
    TECHNICAL_ANALYSIS = "technical_analysis"
    STRATEGIC_PLANNING = "strategic_planning"


class AnalyticalFramework(Enum):
    """Analytical framework types."""
    SWOT = "swot"
    PESTLE = "pestle"
    PORTERS_FIVE_FORCES = "porters_five_forces"
    SYSTEMS_THINKING = "systems_thinking"
    CRITICAL_THINKING = "critical_thinking"


@dataclass
class ResearchProject:
    """Research project metadata and state."""
    project_id: str
    research_brief: str
    domain: ResearchDomain
    methodology_needs: List[str]
    framework: AnalyticalFramework
    created_at: str
    status: str = "active"
    progress: float = 0.0
    findings: List[Dict[str, Any]] = None
    validation_results: Dict[str, Any] = None
    bias_analysis: Dict[str, Any] = None


class IntelligenceAnalyzer:
    """
    Core Intelligence Analyzer class for advanced research projects.
    
    This class orchestrates sophisticated research workflows with:
    - Domain classification and methodology extraction
    - Cross-validation with multiple analytical approaches
    - Bias detection and mitigation
    - Research project lifecycle management
    """

    def __init__(self, moe_orchestrator: MoEOrchestrator, 
                 persona_store: PersonaStore,
                 metrics_calculator: MetricsCalculator,
                 config: Dict[str, Any]):
        """
        Initialize the Intelligence Analyzer.

        Args:
            moe_orchestrator: MoE Orchestrator instance
            persona_store: Persona Store instance
            metrics_calculator: Metrics Calculator instance
            config: Configuration dictionary
        """
        self.moe_orchestrator = moe_orchestrator
        self.persona_store = persona_store
        self.metrics_calculator = metrics_calculator
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Active research projects
        self.active_projects: Dict[str, ResearchProject] = {}
        
        # Bias detection patterns
        self.bias_patterns = {
            'confirmation_bias': [
                r'\b(only supports|confirms that|proves that)\b',
                r'\b(selective evidence|ignores contrary)\b'
            ],
            'selection_bias': [
                r'\b(only considers|excludes|ignores)\b',
                r'\b(limited sample|narrow scope)\b'
            ],
            'anchoring_bias': [
                r'\b(initial assumption|first impression|early data)\b',
                r'\b(overweight|disregard new)\b'
            ]
        }

    def initiate_research_project(self, project_id: str, 
                                research_brief: str) -> ResearchProject:
        """
        Initialize a research project with full lifecycle management.

        Args:
            project_id: Unique project identifier
            research_brief: Detailed research description

        Returns:
            ResearchProject: Initialized project object
        """
        try:
            # Classify research domain
            domain = self._classify_research_domain(research_brief)
            
            # Determine methodology requirements
            methodology_needs = self._determine_methodology_needs(research_brief)
            
            # Select analytical framework
            framework = self._select_analytical_framework(research_brief)
            
            # Create research project
            project = ResearchProject(
                project_id=project_id,
                research_brief=research_brief,
                domain=domain,
                methodology_needs=methodology_needs,
                framework=framework,
                created_at=datetime.utcnow().isoformat() + 'Z'
            )
            
            self.active_projects[project_id] = project
            
            self.logger.info(f"Initiated research project {project_id} in domain {domain.value}")
            
            return project
            
        except Exception as e:
            self.logger.error(f"Failed to initiate research project {project_id}: {str(e)}")
            raise

    def execute_research_analysis(self, project_id: str) -> Dict[str, Any]:
        """
        Execute comprehensive research analysis with cross-validation.

        Args:
            project_id: ID of the research project

        Returns:
            Dict: Complete analysis results with validation
        """
        if project_id not in self.active_projects:
            raise ValueError(f"Research project {project_id} not found")
        
        project = self.active_projects[project_id]
        
        try:
            # Build research knowledge graph
            research_graph = self._build_research_graph(project.research_brief, project)
            
            # Execute multi-method analysis
            analysis_results = self._execute_multi_method_analysis(project, research_graph)
            
            # Perform cross-validation
            validated_findings = self._cross_validate_findings(analysis_results, project)
            
            # Check for analytical biases
            bias_analysis = self._check_analytical_biases(validated_findings, project)
            
            # Update project state
            project.findings = validated_findings
            project.validation_results = analysis_results
            project.bias_analysis = bias_analysis
            project.progress = 100.0
            project.status = "completed"
            
            # Generate comprehensive report
            report = self._generate_research_report(project, validated_findings, bias_analysis)
            
            return report
            
        except Exception as e:
            self.logger.error(f"Research analysis failed for project {project_id}: {str(e)}")
            project.status = "failed"
            raise

    def _classify_research_domain(self, research_brief: str) -> ResearchDomain:
        """
        Classify the research domain using LLM analysis.

        Args:
            research_brief: Research description text

        Returns:
            ResearchDomain: Classified domain
        """
        domain_keywords = {
            ResearchDomain.THREAT_ANALYSIS: ['threat', 'risk', 'vulnerability', 'security', 'attack'],
            ResearchDomain.MARKET_INTELLIGENCE: ['market', 'competitor', 'industry', 'trend', 'demand'],
            ResearchDomain.POLICY_RESEARCH: ['policy', 'regulation', 'law', 'governance', 'compliance'],
            ResearchDomain.TECHNICAL_ANALYSIS: ['technology', 'system', 'architecture', 'implementation'],
            ResearchDomain.STRATEGIC_PLANNING: ['strategy', 'planning', 'vision', 'goals', 'objectives']
        }
        
        brief_lower = research_brief.lower()
        domain_scores = {}
        
        for domain, keywords in domain_keywords.items():
            score = sum(1 for keyword in keywords if keyword in brief_lower)
            domain_scores[domain] = score
        
        # Return domain with highest score
        best_domain = max(domain_scores, key=domain_scores.get)
        return best_domain if domain_scores[best_domain] > 0 else ResearchDomain.STRATEGIC_PLANNING

    def _determine_methodology_needs(self, research_brief: str) -> List[str]:
        """
        Extract methodology requirements from research brief.

        Args:
            research_brief: Research description text

        Returns:
            List[str]: Required methodologies
        """
        methodology_keywords = {
            'quantitative_analysis': ['statistical', 'numerical', 'data-driven', 'metrics'],
            'qualitative_analysis': ['interview', 'survey', 'case study', 'observation'],
            'comparative_analysis': ['compare', 'contrast', 'benchmark', 'relative'],
            'predictive_modeling': ['forecast', 'predict', 'projection', 'trend analysis'],
            'root_cause_analysis': ['cause', 'effect', 'why', 'underlying factors'],
            'cost_benefit_analysis': ['cost', 'benefit', 'ROI', 'economic impact']
        }
        
        brief_lower = research_brief.lower()
        needs = []
        
        for method, keywords in methodology_keywords.items():
            if any(keyword in brief_lower for keyword in keywords):
                needs.append(method)
        
        return needs if needs else ['comparative_analysis', 'qualitative_analysis']

    def _select_analytical_framework(self, research_brief: str) -> AnalyticalFramework:
        """
        Choose appropriate analytical framework.

        Args:
            research_brief: Research description text

        Returns:
            AnalyticalFramework: Selected framework
        """
        framework_keywords = {
            AnalyticalFramework.SWOT: ['strength', 'weakness', 'opportunity', 'threat'],
            AnalyticalFramework.PESTLE: ['political', 'economic', 'social', 'technological', 'legal', 'environmental'],
            AnalyticalFramework.PORTERS_FIVE_FORCES: ['competition', 'supplier', 'buyer', 'substitute', 'barrier'],
            AnalyticalFramework.SYSTEMS_THINKING: ['system', 'interconnected', 'feedback', 'emergent'],
            AnalyticalFramework.CRITICAL_THINKING: ['evaluate', 'assess', 'analyze', 'critique']
        }
        
        brief_lower = research_brief.lower()
        framework_scores = {}
        
        for framework, keywords in framework_keywords.items():
            score = sum(1 for keyword in keywords if keyword in brief_lower)
            framework_scores[framework] = score
        
        # Return framework with highest score
        best_framework = max(framework_scores, key=framework_scores.get)
        return best_framework if framework_scores[best_framework] > 0 else AnalyticalFramework.CRITICAL_THINKING

    def _build_research_graph(self, research_query: str, 
                            project: ResearchProject) -> DynamicKnowledgeGraph:
        """
        Create research knowledge graph from query.

        Args:
            research_query: Research question or query
            project: Research project metadata

        Returns:
            DynamicKnowledgeGraph: Constructed research graph
        """
        # This would integrate with the entity constructor agent
        # For now, create a basic graph structure
        graph = DynamicKnowledgeGraph()
        graph.start_query(project.project_id, research_query)
        
        # Add research-specific nodes and relationships
        # This would be populated by the entity constructor
        return graph

    def _execute_multi_method_analysis(self, project: ResearchProject, 
                                     research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """
        Execute analysis using multiple analytical methods.

        Args:
            project: Research project metadata
            research_graph: Research knowledge graph

        Returns:
            Dict: Analysis results from multiple methods
        """
        analysis_results = {}
        
        # Execute different analytical approaches based on methodology needs
        for method in project.methodology_needs:
            try:
                if method == 'quantitative_analysis':
                    result = self._execute_quantitative_analysis(project, research_graph)
                elif method == 'qualitative_analysis':
                    result = self._execute_qualitative_analysis(project, research_graph)
                elif method == 'comparative_analysis':
                    result = self._execute_comparative_analysis(project, research_graph)
                elif method == 'predictive_modeling':
                    result = self._execute_predictive_analysis(project, research_graph)
                else:
                    result = self._execute_generic_analysis(project, research_graph)
                
                analysis_results[method] = result
                
            except Exception as e:
                self.logger.warning(f"Failed to execute {method}: {str(e)}")
                analysis_results[method] = {"error": str(e)}
        
        return analysis_results

    def _execute_quantitative_analysis(self, project: ResearchProject, 
                                     research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """Execute quantitative analysis."""
        # Placeholder for quantitative analysis logic
        return {"method": "quantitative", "results": "quantitative_analysis_results"}

    def _execute_qualitative_analysis(self, project: ResearchProject, 
                                    research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """Execute qualitative analysis."""
        # Placeholder for qualitative analysis logic
        return {"method": "qualitative", "results": "qualitative_analysis_results"}

    def _execute_comparative_analysis(self, project: ResearchProject, 
                                    research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """Execute comparative analysis."""
        # Placeholder for comparative analysis logic
        return {"method": "comparative", "results": "comparative_analysis_results"}

    def _execute_predictive_analysis(self, project: ResearchProject, 
                                   research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """Execute predictive analysis."""
        # Placeholder for predictive analysis logic
        return {"method": "predictive", "results": "predictive_analysis_results"}

    def _execute_generic_analysis(self, project: ResearchProject, 
                                research_graph: DynamicKnowledgeGraph) -> Dict[str, Any]:
        """Execute generic analysis as fallback."""
        # Use MoE Orchestrator for generic analysis
        try:
            result = self.moe_orchestrator.process_query(project.research_brief)
            return {"method": "generic", "results": result}
        except Exception as e:
            return {"method": "generic", "error": str(e)}

    def _cross_validate_findings(self, analysis_results: Dict[str, Any], 
                               project: ResearchProject) -> List[Dict[str, Any]]:
        """
        Perform multi-method validation and convergence analysis.

        Args:
            analysis_results: Results from multiple analytical methods
            project: Research project metadata

        Returns:
            List[Dict]: Validated findings with confidence scores
        """
        validated_findings = []
        
        # Analyze convergence between different methods
        method_results = list(analysis_results.values())
        
        for i, result in enumerate(method_results):
            if 'error' in result:
                continue
                
            # Calculate confidence based on method agreement
            confidence = self._calculate_method_agreement(result, method_results)
            
            validated_finding = {
                'method': list(analysis_results.keys())[i],
                'finding': result.get('results', ''),
                'confidence': confidence,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
            
            validated_findings.append(validated_finding)
        
        return validated_findings

    def _calculate_method_agreement(self, target_result: Dict[str, Any], 
                                  all_results: List[Dict[str, Any]]) -> float:
        """
        Calculate agreement between analytical methods.

        Args:
            target_result: Target result to validate
            all_results: All method results

        Returns:
            float: Agreement score
        """
        # Simple agreement calculation based on result similarity
        # In practice, this would use more sophisticated similarity measures
        agreement_score = 0.5  # Base score
        
        for result in all_results:
            if result != target_result and 'error' not in result:
                # Calculate similarity (placeholder logic)
                agreement_score += 0.1
        
        return min(agreement_score, 1.0)

    def _check_analytical_biases(self, validated_findings: List[Dict[str, Any]], 
                               project: ResearchProject) -> Dict[str, Any]:
        """
        Detect and analyze analytical biases in findings.

        Args:
            validated_findings: Validated research findings
            project: Research project metadata

        Returns:
            Dict: Bias analysis results
        """
        bias_analysis = {
            'confirmation_bias': [],
            'selection_bias': [],
            'anchoring_bias': [],
            'overall_bias_score': 0.0
        }
        
        # Analyze findings for bias patterns
        for finding in validated_findings:
            finding_text = str(finding.get('finding', ''))
            
            for bias_type, patterns in self.bias_patterns.items():
                for pattern in patterns:
                    import re
                    if re.search(pattern, finding_text, re.IGNORECASE):
                        bias_analysis[bias_type].append({
                            'finding_id': finding.get('method', ''),
                            'pattern': pattern,
                            'text': finding_text[:100]  # Truncate for analysis
                        })
        
        # Calculate overall bias score
        total_biases = sum(len(biases) for biases in bias_analysis.values() if isinstance(biases, list))
        bias_analysis['overall_bias_score'] = min(total_biases * 0.1, 1.0)
        
        return bias_analysis

    def _generate_research_report(self, project: ResearchProject, 
                                validated_findings: List[Dict[str, Any]],
                                bias_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive research report.

        Args:
            project: Research project metadata
            validated_findings: Validated research findings
            bias_analysis: Bias analysis results

        Returns:
            Dict: Complete research report
        """
        report = {
            'project_id': project.project_id,
            'research_domain': project.domain.value,
            'analytical_framework': project.framework.value,
            'methodology_used': project.methodology_needs,
            'findings': validated_findings,
            'bias_analysis': bias_analysis,
            'confidence_level': self._calculate_overall_confidence(validated_findings),
            'recommendations': self._generate_recommendations(validated_findings, bias_analysis),
            'report_generated_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        return report

    def _calculate_overall_confidence(self, validated_findings: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence in research findings."""
        if not validated_findings:
            return 0.0
        
        total_confidence = sum(finding.get('confidence', 0.0) for finding in validated_findings)
        return total_confidence / len(validated_findings)

    def _generate_recommendations(self, validated_findings: List[Dict[str, Any]],
                                bias_analysis: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on findings."""
        recommendations = []
        
        # Add recommendations based on bias analysis
        if bias_analysis['overall_bias_score'] > 0.5:
            recommendations.append("High bias detected - consider additional validation methods")
        
        # Add domain-specific recommendations
        recommendations.append("Continue monitoring for emerging patterns")
        recommendations.append("Validate findings with real-world implementation")
        
        return recommendations

    def get_project_status(self, project_id: str) -> Dict[str, Any]:
        """Get current status of a research project."""
        if project_id not in self.active_projects:
            return {"error": f"Project {project_id} not found"}
        
        project = self.active_projects[project_id]
        return {
            'project_id': project.project_id,
            'status': project.status,
            'progress': project.progress,
            'domain': project.domain.value,
            'framework': project.framework.value,
            'methodology_needs': project.methodology_needs,
            'created_at': project.created_at
        }

    def cleanup_completed_projects(self, max_age_days: int = 7) -> int:
        """Clean up old completed projects."""
        cutoff_date = datetime.utcnow().timestamp() - (max_age_days * 24 * 3600)
        removed_count = 0
        
        projects_to_remove = []
        for project_id, project in self.active_projects.items():
            if project.status == 'completed':
                project_time = datetime.fromisoformat(project.created_at.replace('Z', '+00:00')).timestamp()
                if project_time < cutoff_date:
                    projects_to_remove.append(project_id)
        
        for project_id in projects_to_remove:
            del self.active_projects[project_id]
            removed_count += 1
        
        return removed_count