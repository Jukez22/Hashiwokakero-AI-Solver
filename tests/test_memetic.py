# """Unit tests for the memetic local search components."""

# import unittest

# from src.core.constraints import check_crossing_constraints, check_degree_limits
# from src.core.graph import build_graph
# from src.core.puzzle import Puzzle
# from src.core.validator import validate_solution
# from src.memetic import (
#     EvaluationWeights,
#     LocalSearchResult,
#     adjust_bridges,
#     evaluate_candidate,
#     local_search,
#     local_search_with_details,
#     merge_sub_networks,
#     review_bridges,
# )


# class TestBridgeAdjustment(unittest.TestCase):
#     """Tests for shared candidate evaluation and Bridge Adjustment."""

#     @staticmethod
#     def _build_two_island_graph():
#         puzzle = Puzzle.from_problem("1 3\n2 - 2")
#         return build_graph(puzzle)

#     @staticmethod
#     def _build_l_shaped_graph():
#         # Islands: (0,0)=2, (0,2)=3, (2,2)=1
#         # Edges: (0,1) horizontal, (1,2) vertical
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 3\n"
#             "- - -\n"
#             "- - 1"
#         )
#         return build_graph(puzzle)

#     def test_evaluate_candidate_reports_violations_accurately(self) -> None:
#         graph = self._build_l_shaped_graph()
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         # All zeros -> degree_error = 2 + 3 + 1 = 6, 3 components (2 disconnected)
#         empty = {edge_lookup[(0, 1)]: 0, edge_lookup[(1, 2)]: 0}
#         result = evaluate_candidate(graph, empty)

#         self.assertEqual(result.degree_error, 6)
#         self.assertEqual(result.crossing_count, 0)
#         self.assertEqual(result.component_count, 3)
#         self.assertFalse(result.is_valid)
#         self.assertGreater(result.total_penalty, 0.0)

#     def test_adjust_bridges_solves_empty_two_island_puzzle(self) -> None:
#         graph = self._build_two_island_graph()
#         initial = {edge.id: 0 for edge in graph.edges}

#         improved = adjust_bridges(graph, initial)

#         self.assertEqual(improved, {0: 2})
#         self.assertEqual(initial, {0: 0})  # Original input must not be mutated.
#         self.assertTrue(validate_solution(graph, improved))

#     def test_adjust_bridges_fixes_under_and_over_connected_edges(self) -> None:
#         graph = self._build_l_shaped_graph()
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}

#         # Under-connected start: (0,1)=1, (1,2)=0 -> valid (0,1)=2, (1,2)=1.
#         under_connected = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(1, 2)]: 0,
#         }
#         improved_under = adjust_bridges(graph, under_connected)
#         self.assertTrue(all(v in (0, 1, 2) for v in improved_under.values()))
#         self.assertTrue(check_degree_limits(graph, improved_under))
#         self.assertTrue(check_crossing_constraints(graph, improved_under))
#         self.assertTrue(validate_solution(graph, improved_under))

#         # Over-connected start: (0,1)=2, (1,2)=2 -> valid (0,1)=2, (1,2)=1.
#         over_connected = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(1, 2)]: 2,
#         }
#         improved_over = adjust_bridges(graph, over_connected)
#         self.assertTrue(validate_solution(graph, improved_over))

#     def test_adjust_bridges_prefers_removing_crossing_over_non_crossing(self) -> None:
#         # Solvable 6-island puzzle:
#         # 0:(0,0)=2  1:(0,1)=3  2:(0,2)=2
#         # 3:(1,0)=1             4:(1,2)=1
#         #            5:(2,1)=1
#         # Edge (3,4) crosses (1,5). Valid solution sets (3,4)=0 and (1,5)=1.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 3 2\n"
#             "1 - 1\n"
#             "- 1 -"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(1, 2)]: 1,
#             edge_lookup[(0, 3)]: 1,
#             edge_lookup[(1, 5)]: 1,
#             edge_lookup[(2, 4)]: 1,
#             edge_lookup[(3, 4)]: 1,  # Extra bridge creating a crossing with (1,5)
#         }
#         before_eval = evaluate_candidate(graph, initial)

#         improved = adjust_bridges(graph, initial)
#         after_eval = evaluate_candidate(graph, improved)

#         self.assertLess(after_eval.total_penalty, before_eval.total_penalty)
#         self.assertEqual(after_eval.crossing_count, 0)
#         self.assertTrue(validate_solution(graph, improved))

#     def test_adjust_bridges_preserves_already_valid_solution(self) -> None:
#         graph = self._build_l_shaped_graph()
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         valid = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(1, 2)]: 1,
#         }

#         result = adjust_bridges(graph, valid)

#         self.assertEqual(result, valid)
#         self.assertIsNot(result, valid)
#         self.assertTrue(validate_solution(graph, result))

#     def test_adjust_bridges_zero_iterations_returns_copy_unchanged(self) -> None:
#         graph = self._build_two_island_graph()
#         initial = {0: 0}

#         result = adjust_bridges(graph, initial, max_iterations=0)

#         self.assertEqual(result, initial)
#         self.assertIsNot(result, initial)

#     def test_adjust_bridges_never_worsens_solution(self) -> None:
#         # 2x2 square puzzle where all islands need 2:
#         # Start with a balanced-degree-error or partial local optimum.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 2\n"
#             "- - -\n"
#             "2 - 2"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         # Two disconnected parallel bars: top (0,1)=2, bottom (2,3)=2.
#         # Every island already has degree 2, so Bridge Adjustment cannot improve
#         # with single-edge moves and must not degrade the solution.
#         initial = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(0, 2)]: 0,
#             edge_lookup[(1, 3)]: 0,
#             edge_lookup[(2, 3)]: 2,
#         }
#         before_eval = evaluate_candidate(graph, initial)

#         result = adjust_bridges(graph, initial)
#         after_eval = evaluate_candidate(graph, result)

#         self.assertLessEqual(after_eval.total_penalty, before_eval.total_penalty)
#         self.assertEqual(result, initial)

#     def test_adjust_bridges_invalid_inputs_raise(self) -> None:
#         graph = self._build_two_island_graph()

#         with self.assertRaises(TypeError):
#             adjust_bridges("not_a_graph", {0: 1})  # type: ignore[arg-type]

#         with self.assertRaises(TypeError):
#             adjust_bridges(graph, [0])  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {})  # Missing edge 0

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {0: 1, 99: 0})  # Unknown edge 99

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {0: 3})  # Out-of-range bridge count

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {0: True})  # Boolean must be rejected

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {0: 1}, max_iterations=-1)

#         with self.assertRaises(ValueError):
#             adjust_bridges(graph, {0: 1}, max_iterations=True)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             EvaluationWeights(degree_weight=0)

#         with self.assertRaises(TypeError):
#             EvaluationWeights(crossing_weight=True)  # type: ignore[arg-type]


# class TestBridgeReviewing(unittest.TestCase):
#     """Tests for Bridge Reviewing (direction swapping)."""

#     @staticmethod
#     def _build_l_shaped_graph():
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 3\n"
#             "- - -\n"
#             "- - 1"
#         )
#         return build_graph(puzzle)

#     def test_review_bridges_resolves_local_optimum_via_direction_swap(self) -> None:
#         # L-shaped puzzle: 0:(0,0)=2, 1:(0,2)=3, 2:(2,2)=1
#         # Initial state has Island 1 already at degree 3, so Bridge Adjustment
#         # cannot improve it, whereas swapping one bridge from (1,2) to (0,1)
#         # solves the puzzle completely.
#         graph = self._build_l_shaped_graph()
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         local_optimum = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(1, 2)]: 2,
#         }

#         self.assertEqual(adjust_bridges(graph, local_optimum), local_optimum)

#         improved = review_bridges(graph, local_optimum)

#         self.assertEqual(local_optimum, {edge_lookup[(0, 1)]: 1, edge_lookup[(1, 2)]: 2})
#         self.assertTrue(all(v in (0, 1, 2) for v in improved.values()))
#         self.assertTrue(check_degree_limits(graph, improved))
#         self.assertTrue(check_crossing_constraints(graph, improved))
#         self.assertTrue(validate_solution(graph, improved))

#     def test_review_bridges_eliminates_crossing_by_redirecting_bridges(self) -> None:
#         # 6-island puzzle:
#         # 0:(0,0)=2  1:(0,1)=1
#         # 2:(1,0)=3             3:(1,2)=1
#         # 4:(2,0)=2  5:(2,1)=1
#         # Valid solution: (0,1)=1, (0,2)=1, (2,3)=1, (2,4)=1, (4,5)=1, (1,5)=0.
#         # Bad start has (1,5)=1 crossing (2,3)=1, and (0,2)=2 instead of (2,4)=1.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 1 -\n"
#             "3 - 1\n"
#             "2 1 -"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 0,
#             edge_lookup[(0, 2)]: 2,
#             edge_lookup[(1, 5)]: 1,  # Crosses (2, 3)
#             edge_lookup[(2, 3)]: 1,
#             edge_lookup[(2, 4)]: 0,
#             edge_lookup[(4, 5)]: 1,
#         }
#         before_eval = evaluate_candidate(graph, initial)

#         improved = review_bridges(graph, initial)
#         after_eval = evaluate_candidate(graph, improved)

#         self.assertLess(after_eval.total_penalty, before_eval.total_penalty)
#         self.assertEqual(after_eval.crossing_count, 0)
#         self.assertTrue(validate_solution(graph, improved))

#     def test_review_bridges_supports_double_bridge_transfer(self) -> None:
#         # 6-island puzzle where moving only 1 bridge off a crossing double bridge
#         # keeps crossing_count == 1 (net delta = 0), while transferring all 2
#         # bridges in one step eliminates the crossing (net delta = -5).
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 2 -\n"
#             "4 - 2\n"
#             "2 2 -"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 0,
#             edge_lookup[(0, 2)]: 2,
#             edge_lookup[(1, 5)]: 2,  # Double bridge crossing (2, 3)=2
#             edge_lookup[(2, 3)]: 2,
#             edge_lookup[(2, 4)]: 0,
#             edge_lookup[(4, 5)]: 2,
#         }
#         before_eval = evaluate_candidate(graph, initial)

#         improved = review_bridges(graph, initial)
#         after_eval = evaluate_candidate(graph, improved)

#         self.assertLess(after_eval.total_penalty, before_eval.total_penalty)
#         self.assertEqual(after_eval.crossing_count, 0)
#         self.assertTrue(all(v in (0, 1, 2) for v in improved.values()))

#     def test_review_bridges_preserves_valid_and_zero_iterations(self) -> None:
#         graph = self._build_l_shaped_graph()
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         valid = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(1, 2)]: 1,
#         }

#         self.assertEqual(review_bridges(graph, valid), valid)
#         self.assertIsNot(review_bridges(graph, valid), valid)

#         suboptimal = {edge_lookup[(0, 1)]: 1, edge_lookup[(1, 2)]: 2}
#         unchanged = review_bridges(graph, suboptimal, max_iterations=0)
#         self.assertEqual(unchanged, suboptimal)
#         self.assertIsNot(unchanged, suboptimal)

#     def test_review_bridges_never_worsens_and_rejects_invalid_inputs(self) -> None:
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 2\n"
#             "- - -\n"
#             "2 - 2"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         # Disconnected 2-component state where no single-island swap helps.
#         disconnected = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(0, 2)]: 0,
#             edge_lookup[(1, 3)]: 0,
#             edge_lookup[(2, 3)]: 2,
#         }
#         before_eval = evaluate_candidate(graph, disconnected)
#         result = review_bridges(graph, disconnected)
#         after_eval = evaluate_candidate(graph, result)

#         self.assertLessEqual(after_eval.total_penalty, before_eval.total_penalty)

#         with self.assertRaises(TypeError):
#             review_bridges("invalid", disconnected)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             review_bridges(graph, disconnected, max_iterations=-1)

#         with self.assertRaises(ValueError):
#             review_bridges(graph, disconnected, max_iterations=False)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             review_bridges(graph, {0: 1})  # Missing edges


# class TestSubNetworking(unittest.TestCase):
#     """Tests for Sub-networking (detecting and merging isolated components)."""

#     def test_merge_sub_networks_merges_two_components_preserving_degrees(self) -> None:
#         # 2x2 square puzzle where every island needs 2 bridges:
#         # 0:(0,0)=2  1:(0,2)=2
#         # 2:(2,0)=2  3:(2,2)=2
#         # Two parallel horizontal double bridges satisfy all degrees and have
#         # zero crossings, so Bridge Adjustment and Bridge Reviewing cannot fix
#         # the disconnected components. Sub-networking rewires them into a cycle.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 2\n"
#             "- - -\n"
#             "2 - 2"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         disconnected = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(0, 2)]: 0,
#             edge_lookup[(1, 3)]: 0,
#             edge_lookup[(2, 3)]: 2,
#         }

#         self.assertEqual(adjust_bridges(graph, disconnected), disconnected)
#         self.assertEqual(review_bridges(graph, disconnected), disconnected)

#         merged = merge_sub_networks(graph, disconnected)
#         merged_eval = evaluate_candidate(graph, merged)

#         self.assertEqual(
#             disconnected,
#             {
#                 edge_lookup[(0, 1)]: 2,
#                 edge_lookup[(0, 2)]: 0,
#                 edge_lookup[(1, 3)]: 0,
#                 edge_lookup[(2, 3)]: 2,
#             },
#         )
#         self.assertEqual(merged_eval.component_count, 1)
#         self.assertEqual(merged_eval.degree_error, 0)
#         self.assertEqual(merged_eval.crossing_count, 0)
#         self.assertTrue(validate_solution(graph, merged))

#     def test_merge_sub_networks_merges_larger_six_island_components(self) -> None:
#         # 6-island grid:
#         # 0:(0,0)=2  1:(0,2)=4  2:(0,4)=2
#         # 3:(2,0)=2  4:(2,2)=4  5:(2,4)=2
#         # Initial state forms two disconnected horizontal chains: {0,1,2} and {3,4,5}.
#         puzzle = Puzzle.from_problem(
#             "3 5\n"
#             "2 - 4 - 2\n"
#             "- - - - -\n"
#             "2 - 4 - 2"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         disconnected = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(1, 2)]: 2,
#             edge_lookup[(3, 4)]: 2,
#             edge_lookup[(4, 5)]: 2,
#             edge_lookup[(0, 3)]: 0,
#             edge_lookup[(1, 4)]: 0,
#             edge_lookup[(2, 5)]: 0,
#         }

#         merged = merge_sub_networks(graph, disconnected)
#         merged_eval = evaluate_candidate(graph, merged)

#         self.assertEqual(merged_eval.component_count, 1)
#         self.assertTrue(all(v in (0, 1, 2) for v in merged.values()))
#         self.assertTrue(check_degree_limits(graph, merged))
#         self.assertTrue(check_crossing_constraints(graph, merged))
#         self.assertTrue(validate_solution(graph, merged))

#     def test_merge_sub_networks_direct_bridge_merge_when_degrees_allow(self) -> None:
#         # L-shaped puzzle: 0:(0,0)=2, 1:(0,2)=3, 2:(2,2)=1
#         # Initial: (0,1)=2, (1,2)=0 -> {0,1} and {2} are disconnected.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 3\n"
#             "- - -\n"
#             "- - 1"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 2,
#             edge_lookup[(1, 2)]: 0,
#         }

#         merged = merge_sub_networks(graph, initial)

#         self.assertTrue(validate_solution(graph, merged))

#     def test_merge_sub_networks_avoids_creating_crossing_bridges(self) -> None:
#         # 6-island puzzle where edge (3,4) crosses active edge (1,5)=1:
#         # 0:(0,0)=2  1:(0,1)=3  2:(0,2)=2
#         # 3:(1,0)=1             4:(1,2)=1
#         #            5:(2,1)=1
#         # Component {3} is isolated because (0,3)=0; component {4} is isolated
#         # because (2,4)=0. Direct edge (3,4) crosses (1,5)=1, so Sub-networking
#         # must merge using non-crossing edges (0,3) and (2,4) instead.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 3 2\n"
#             "1 - 1\n"
#             "- 1 -"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(1, 2)]: 1,
#             edge_lookup[(1, 5)]: 1,
#             edge_lookup[(0, 3)]: 0,
#             edge_lookup[(2, 4)]: 0,
#             edge_lookup[(3, 4)]: 0,  # Crosses (1, 5)
#         }

#         merged = merge_sub_networks(graph, initial)
#         merged_eval = evaluate_candidate(graph, merged)

#         self.assertEqual(merged_eval.crossing_count, 0)
#         self.assertEqual(merged_eval.component_count, 1)
#         self.assertTrue(validate_solution(graph, merged))

#     def test_merge_sub_networks_preserves_connected_and_never_worsens(self) -> None:
#         # Unmergeable 2-component puzzle: clues are all 1, so flipping
#         # horizontal bars to vertical bars keeps 2 components (no improvement).
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "1 - 1\n"
#             "- - -\n"
#             "1 - 1"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         unmergeable = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(0, 2)]: 0,
#             edge_lookup[(1, 3)]: 0,
#             edge_lookup[(2, 3)]: 1,
#         }
#         before_eval = evaluate_candidate(graph, unmergeable)
#         result = merge_sub_networks(graph, unmergeable)
#         after_eval = evaluate_candidate(graph, result)

#         self.assertLessEqual(after_eval.total_penalty, before_eval.total_penalty)
#         self.assertEqual(result, unmergeable)

#         # Already connected valid solution -> returned unchanged as a copy.
#         valid_puzzle = Puzzle.from_problem("1 3\n2 - 2")
#         valid_graph = build_graph(valid_puzzle)
#         valid = {0: 2}
#         self.assertEqual(merge_sub_networks(valid_graph, valid), valid)
#         self.assertIsNot(merge_sub_networks(valid_graph, valid), valid)

#         # max_iterations=0 -> copy unchanged.
#         unchanged = merge_sub_networks(graph, unmergeable, max_iterations=0)
#         self.assertEqual(unchanged, unmergeable)
#         self.assertIsNot(unchanged, unmergeable)

#     def test_merge_sub_networks_invalid_inputs_raise(self) -> None:
#         puzzle = Puzzle.from_problem("1 3\n2 - 2")
#         graph = build_graph(puzzle)

#         with self.assertRaises(TypeError):
#             merge_sub_networks("invalid", {0: 2})  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             merge_sub_networks(graph, {0: 2}, max_iterations=-1)

#         with self.assertRaises(ValueError):
#             merge_sub_networks(graph, {0: 2}, max_iterations=True)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             merge_sub_networks(graph, {0: 3})


# class TestLocalSearch(unittest.TestCase):
#     """Integration tests for the combined Local Search coordinator."""

#     def test_local_search_combines_adjustment_and_reviewing(self) -> None:
#         # L-shaped puzzle: 0:(0,0)=2, 1:(0,2)=3, 2:(2,2)=1.
#         # Starting at (0,1)=0, (1,2)=2:
#         # Bridge Adjustment lifts (0,1) -> 1, then Bridge Reviewing swaps (1,2)->(0,1)
#         # to yield the valid solution (0,1)=2, (1,2)=1.
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 - 3\n"
#             "- - -\n"
#             "- - 1"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 0,
#             edge_lookup[(1, 2)]: 2,
#         }

#         improved = local_search(graph, initial)

#         self.assertEqual(initial, {edge_lookup[(0, 1)]: 0, edge_lookup[(1, 2)]: 2})
#         self.assertTrue(validate_solution(graph, improved))

#     def test_local_search_combines_adjustment_and_sub_networking(self) -> None:
#         # 6-island puzzle:
#         # 0:(0,0)=2  1:(0,2)=4  2:(0,4)=2
#         # 3:(2,0)=2  4:(2,2)=4  5:(2,4)=2
#         # Initial state has an under-connected edge (0,1)=1 AND two disconnected
#         # horizontal chains {0,1,2} and {3,4,5}.
#         puzzle = Puzzle.from_problem(
#             "3 5\n"
#             "2 - 4 - 2\n"
#             "- - - - -\n"
#             "2 - 4 - 2"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         initial = {
#             edge_lookup[(0, 1)]: 1,  # Under-connected
#             edge_lookup[(1, 2)]: 2,
#             edge_lookup[(3, 4)]: 2,
#             edge_lookup[(4, 5)]: 2,
#             edge_lookup[(0, 3)]: 0,
#             edge_lookup[(1, 4)]: 0,
#             edge_lookup[(2, 5)]: 0,
#         }

#         result = local_search_with_details(graph, initial)

#         self.assertIsInstance(result, LocalSearchResult)
#         self.assertGreater(result.initial_evaluation.total_penalty, 0.0)
#         self.assertEqual(result.final_evaluation.total_penalty, 0.0)
#         self.assertTrue(result.final_evaluation.is_valid)
#         self.assertGreaterEqual(result.iterations, 1)
#         self.assertTrue(validate_solution(graph, result.assignments))

#     def test_local_search_solves_from_empty_with_crossings_present(self) -> None:
#         # 6-island puzzle with crossing candidate edges (1,5) and (3,4):
#         # 0:(0,0)=2  1:(0,1)=3  2:(0,2)=2
#         # 3:(1,0)=1             4:(1,2)=1
#         #            5:(2,1)=1
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "2 3 2\n"
#             "1 - 1\n"
#             "- 1 -"
#         )
#         graph = build_graph(puzzle)
#         empty = {edge.id: 0 for edge in graph.edges}

#         improved = local_search(graph, empty)
#         final_eval = evaluate_candidate(graph, improved)

#         self.assertTrue(all(v in (0, 1, 2) for v in improved.values()))
#         self.assertTrue(check_degree_limits(graph, improved))
#         self.assertTrue(check_crossing_constraints(graph, improved))
#         self.assertEqual(final_eval.component_count, 1)
#         self.assertTrue(validate_solution(graph, improved))

#     def test_local_search_preserves_valid_and_zero_iteration_limits(self) -> None:
#         puzzle = Puzzle.from_problem("1 3\n2 - 2")
#         graph = build_graph(puzzle)

#         valid = {0: 2}
#         details_valid = local_search_with_details(graph, valid)
#         self.assertEqual(details_valid.assignments, valid)
#         self.assertIsNot(details_valid.assignments, valid)
#         self.assertEqual(details_valid.iterations, 0)
#         self.assertTrue(details_valid.final_evaluation.is_valid)

#         empty = {0: 0}
#         zero_outer = local_search_with_details(graph, empty, max_iterations=0)
#         self.assertEqual(zero_outer.assignments, empty)
#         self.assertEqual(zero_outer.iterations, 0)

#         zero_inner = local_search_with_details(graph, empty, operator_iterations=0)
#         self.assertEqual(zero_inner.assignments, empty)
#         self.assertEqual(zero_inner.iterations, 0)

#     def test_local_search_never_worsens_and_rejects_invalid_inputs(self) -> None:
#         puzzle = Puzzle.from_problem(
#             "3 3\n"
#             "1 - 1\n"
#             "- - -\n"
#             "1 - 1"
#         )
#         graph = build_graph(puzzle)
#         edge_lookup = {edge.key: edge.id for edge in graph.edges}
#         unmergeable = {
#             edge_lookup[(0, 1)]: 1,
#             edge_lookup[(0, 2)]: 0,
#             edge_lookup[(1, 3)]: 0,
#             edge_lookup[(2, 3)]: 1,
#         }
#         result = local_search_with_details(graph, unmergeable)
#         self.assertLessEqual(
#             result.final_evaluation.total_penalty,
#             result.initial_evaluation.total_penalty,
#         )

#         with self.assertRaises(TypeError):
#             local_search("invalid", unmergeable)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             local_search(graph, unmergeable, max_iterations=-1)

#         with self.assertRaises(ValueError):
#             local_search(graph, unmergeable, operator_iterations=-1)

#         with self.assertRaises(ValueError):
#             local_search(graph, unmergeable, max_iterations=True)  # type: ignore[arg-type]

#         with self.assertRaises(ValueError):
#             local_search(graph, {0: 1})  # Missing edges


# if __name__ == "__main__":
#     unittest.main()




from unittest.mock import patch
from src.core.puzzle import Puzzle
from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)
from src.algorithms.base_solver import SolverResult


def test_local_search_callback_is_called():
    """Verify that GA actually invokes the MA Local Search callback."""

    puzzle = Puzzle.from_problem(
        problem="""
        7 7
        3 - - 3 - - 3
        - - - - - - -
        4 - 4 - - 3 -
        - - - - - - -
        - - 3 - - 4 4
        - - - - - - -
        3 - - 3 - - 3
        """,
        case_id="MEDIUM_MA_CALLBACK_TEST",
    )

    config = MemeticConfig(
        population_size=20,
        generations=10,
        local_search_rate=1.0,
        local_search_iterations=3,
        elitism=2,
        random_seed=42,
    )

    solver = MemeticAlgorithmSolver(config=config)

    # Track actual calls while preserving the real callback behavior.
    with patch.object(
        solver,
        "_local_search_callback",
        wraps=solver._local_search_callback,
    ) as callback_spy:

        result = solver.solve(puzzle)

    print("\nLocal Search Callback Test:")
    print("Callback Calls:", callback_spy.call_count)
    print("Success:", result.success)
    print("Best Fitness:", result.metadata.get("best_fitness"))
    print("Generations:", result.metadata.get("generations_run"))
    print("Runtime:", result.runtime_seconds)

    assert callback_spy.call_count > 0, (
        "Local Search callback was never called by GA."
    )

    assert result.metadata["algorithm"] == "MA"

    print("Local Search Callback Test: PASSED")


if __name__ == "__main__":
    test_local_search_callback_is_called()
