"""
GitHub API Client Example

Demonstrates using the http.el module to interact with GitHub's REST API.
This example shows how to:
- Make authenticated API requests
- Handle JSON responses
- Work with sessions for persistent headers
- Implement pagination
- Handle rate limiting
- Error handling

Usage:
	python api_client.py <username>
	python api_client.py microsoft
"""

import sys
from el.stdlib.http import http


def get_user_info(username):
	"""Fetch GitHub user information."""
	url = f"https://api.github.com/users/{username}"

	# Make request with User-Agent header (required by GitHub API)
	response = http.get(url, headers={
		'User-Agent': 'EL-HTTP-Client/1.0',
		'Accept': 'application/vnd.github.v3+json'
	})

	if not response.ok:
		print(f"Error: HTTP {response.status_code}")
		return None

	return response.json()


def get_user_repos(username, per_page=10):
	"""Fetch user's repositories with pagination."""
	url = f"https://api.github.com/users/{username}/repos"

	# Use query parameters for pagination and sorting
	response = http.get(url,
		params={
			'per_page': per_page,
			'sort': 'updated',
			'direction': 'desc'
		},
		headers={
			'User-Agent': 'EL-HTTP-Client/1.0',
			'Accept': 'application/vnd.github.v3+json'
		}
	)

	if not response.ok:
		print(f"Error fetching repositories: HTTP {response.status_code}")
		return []

	return response.json()


def get_repo_languages(owner, repo):
	"""Fetch programming languages used in a repository."""
	url = f"https://api.github.com/repos/{owner}/{repo}/languages"

	response = http.get(url, headers={
		'User-Agent': 'EL-HTTP-Client/1.0'
	})

	if response.ok:
		return response.json()
	return {}


def check_rate_limit():
	"""Check GitHub API rate limit status."""
	response = http.get('https://api.github.com/rate_limit', headers={
		'User-Agent': 'EL-HTTP-Client/1.0'
	})

	if response.ok:
		data = response.json()
		limit = data['rate']['limit']
		remaining = data['rate']['remaining']
		reset_time = data['rate']['reset']

		print(f"\nAPI Rate Limit:")
		print(f"  Limit: {limit} requests/hour")
		print(f"  Remaining: {remaining} requests")
		print(f"  Resets at: {reset_time}")
	else:
		print(f"Failed to check rate limit: {response.status_code}")


def search_repositories(query, max_results=5):
	"""Search for repositories using GitHub's search API."""
	url = "https://api.github.com/search/repositories"

	response = http.get(url,
		params={
			'q': query,
			'sort': 'stars',
			'order': 'desc',
			'per_page': max_results
		},
		headers={
			'User-Agent': 'EL-HTTP-Client/1.0',
			'Accept': 'application/vnd.github.v3+json'
		}
	)

	if not response.ok:
		print(f"Search failed: HTTP {response.status_code}")
		return []

	data = response.json()
	return data.get('items', [])


def demo_with_session(username):
	"""Demonstrate using a Session for multiple requests with persistent headers."""
	print("\n--- Using Session for Multiple Requests ---")

	# Create session with common headers
	session = http.Session()
	session.headers['User-Agent'] = 'EL-HTTP-Client/1.0'
	session.headers['Accept'] = 'application/vnd.github.v3+json'

	# Make multiple requests using the same session
	print(f"\nFetching user info for: {username}")
	user_response = session.get(f"https://api.github.com/users/{username}")

	if user_response.ok:
		user = user_response.json()
		print(f"  Name: {user.get('name', 'N/A')}")
		print(f"  Followers: {user.get('followers', 0)}")
		print(f"  Public Repos: {user.get('public_repos', 0)}")

		# Fetch followers using same session
		followers_response = session.get(f"https://api.github.com/users/{username}/followers",
										params={'per_page': 5})

		if followers_response.ok:
			followers = followers_response.json()
			print(f"\n  Recent Followers ({len(followers)}):")
			for follower in followers:
				print(f"    - {follower['login']}")


def main():
	"""Main entry point."""
	if len(sys.argv) < 2:
		print("Usage: python api_client.py <github-username>")
		print("Example: python api_client.py microsoft")
		return

	username = sys.argv[1]

	print("=" * 60)
	print(f"GitHub API Client - User: {username}")
	print("=" * 60)

	# Fetch user information
	print("\n--- User Information ---")
	user_info = get_user_info(username)

	if user_info:
		print(f"Username: {user_info.get('login', 'N/A')}")
		print(f"Name: {user_info.get('name', 'N/A')}")
		print(f"Company: {user_info.get('company', 'N/A')}")
		print(f"Location: {user_info.get('location', 'N/A')}")
		print(f"Bio: {user_info.get('bio', 'N/A')}")
		print(f"Public Repos: {user_info.get('public_repos', 0)}")
		print(f"Followers: {user_info.get('followers', 0)}")
		print(f"Following: {user_info.get('following', 0)}")
		print(f"Created: {user_info.get('created_at', 'N/A')}")
	else:
		print(f"User '{username}' not found or error occurred")
		return

	# Fetch repositories
	print("\n--- Recent Repositories ---")
	repos = get_user_repos(username, per_page=5)

	if repos:
		for i, repo in enumerate(repos, 1):
			print(f"\n{i}. {repo['name']}")
			print(f"   Description: {repo.get('description', 'No description')}")
			print(f"   Stars: {repo.get('stargazers_count', 0)}")
			print(f"   Forks: {repo.get('forks_count', 0)}")
			print(f"   Language: {repo.get('language', 'N/A')}")
			print(f"   Updated: {repo.get('updated_at', 'N/A')}")

			# Fetch languages for first repo
			if i == 1:
				languages = get_repo_languages(username, repo['name'])
				if languages:
					print(f"   Languages: {', '.join(languages.keys())}")
	else:
		print("No repositories found")

	# Demonstrate session usage
	demo_with_session(username)

	# Check rate limit
	check_rate_limit()

	# Bonus: Search example
	print("\n--- Search Example ---")
	print("Searching for: 'language:python stars:>10000'")
	results = search_repositories('language:python stars:>10000', max_results=3)

	if results:
		print(f"\nTop {len(results)} Python repositories:")
		for i, repo in enumerate(results, 1):
			print(f"\n{i}. {repo['full_name']}")
			print(f"   ⭐ Stars: {repo['stargazers_count']:,}")
			print(f"   Description: {repo.get('description', 'No description')[:80]}")

	print("\n" + "=" * 60)
	print("Done!")


if __name__ == '__main__':
	try:
		main()
	except KeyboardInterrupt:
		print("\n\nAborted by user")
	except Exception as e:
		print(f"\nError: {e}")
		import traceback
		traceback.print_exc()
