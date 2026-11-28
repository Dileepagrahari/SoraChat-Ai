import { Icon, type IconName } from './Icon'

interface PromptSuggestion {
  title: string
  prompt: string
  icon: IconName
}

const suggestions: PromptSuggestion[] = [
  {
    title: 'Explain a concept',
    prompt: 'Explain a complex programming concept in simple terms.',
    icon: 'sparkles',
  },
  {
    title: 'Review some code',
    prompt: 'What should I look for when reviewing a pull request?',
    icon: 'code',
  },
  {
    title: 'Debug an issue',
    prompt: 'Help me make a plan to debug an issue in my application.',
    icon: 'bug',
  },
  {
    title: 'Write documentation',
    prompt: 'Help me write clear documentation for a software project.',
    icon: 'file',
  },
]

interface WelcomeScreenProps {
  onPromptSelected: (prompt: string) => void
}

export function WelcomeScreen({ onPromptSelected }: WelcomeScreenProps) {
  return (
    <section aria-labelledby="welcome-title" className="welcome-screen">
      <div className="welcome-mark">
        <Icon name="sparkles" size={25} />
      </div>
      <p className="eyebrow">YOUR AI WORKSPACE</p>
      <h1 id="welcome-title">A clearer way to think through code.</h1>
      <p className="welcome-description">
        Ask a question, explore an idea, or get unstuck on your next build.
      </p>
      <div aria-label="Suggested prompts" className="suggestion-grid">
        {suggestions.map((suggestion) => (
          <button
            className="suggestion-card"
            key={suggestion.title}
            onClick={() => onPromptSelected(suggestion.prompt)}
            type="button"
          >
            <span className="suggestion-icon">
              <Icon name={suggestion.icon} size={17} />
            </span>
            <span className="suggestion-copy">
              <span className="suggestion-title">{suggestion.title}</span>
              <span className="suggestion-prompt">{suggestion.prompt}</span>
            </span>
            <span aria-hidden="true" className="suggestion-arrow">↗</span>
          </button>
        ))}
      </div>
      <div className="welcome-note">
        <span className="welcome-note-line" />
        <span>Thoughtful tools for thoughtful work</span>
        <span className="welcome-note-line" />
      </div>
    </section>
  )
}
