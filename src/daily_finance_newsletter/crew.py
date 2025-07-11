from crewai import Agent, Task, Crew, Process
from crewai.project import CrewBase, agent, task, crew

# Import your custom tools
from daily_finance_newsletter.tools.market_data_tool import MarketDataTool
from daily_finance_newsletter.tools.serper_tool import SerperTool

@CrewBase
class DailyFinanceNewsletter:
    """
    Main Crew definition referencing agents.yaml keys:
      - market_data_agent
      - news_summarizer
      - news_behind_the_news_agent
      - newsletter_writer
      - editor_agent

    And tasks.yaml keys:
      - fetch_markets_task
      - summarize_news_task
      - news_behind_the_news_task
      - write_newsletter_task
      - editor_task
    """

    @agent
    def market_data_agent(self) -> Agent:
        """
        Agent that fetches day-before close data (gold, silver,
        indexes, etc.) using the MarketDataTool with Alpha Vantage API.
        """
        return Agent(
            config=self.agents_config["market_data_agent"],
            tools=[MarketDataTool()]
        )

    @agent
    def news_summarizer(self) -> Agent:
        """
        Agent that searches the web (via Serper) for top news 
        relevant to a 55+ conservative demographic, 
        summarizing key headlines in bullet points.
        """
        return Agent(
            config=self.agents_config["news_summarizer"],
            tools=[SerperTool()]
        )

    @agent
    def news_behind_the_news_agent(self) -> Agent:
        """
        Agent for 'The News Behind The News' section, 
        which finds overshadowed or deeper stories from yesterday 
        and comments on them in Bill Bonner’s style.
        """
        return Agent(
            config=self.agents_config["news_behind_the_news_agent"],
            tools=[SerperTool()]
        )

    @agent
    def newsletter_writer(self) -> Agent:
        """
        Final writing agent that compiles the complete newsletter text, 
        placing 'The News Behind The News' below or in the main body 
        as desired, in Bill Bonner's style.
        """
        return Agent(
            config=self.agents_config["newsletter_writer"]
        )

    @agent
    def editor_agent(self) -> Agent:
        """
        Editor Agent that removes redundant phrases 
        and personal references to Bill Bonner, 
        signing off with 'Wealth Protection Research Team.'
        """
        return Agent(
            config=self.agents_config["editor_agent"]
        )

    @task
    def fetch_markets_task(self) -> Task:
        """
        Uses market_data_agent to retrieve day-before close prices.
        References 'fetch_markets_task' in tasks.yaml.
        """
        return Task(config=self.tasks_config["fetch_markets_task"])

    @task
    def summarize_news_task(self) -> Task:
        """
        Uses news_summarizer to get top 3 headlines or so, 
        producing bullet summaries for the newsletter.
        References 'summarize_news_task' in tasks.yaml.
        """
        return Task(config=self.tasks_config["summarize_news_task"])

    @task
    def news_behind_the_news_task(self) -> Task:
        """
        Uses news_behind_the_news_agent to provide deeper commentary 
        on overshadowed day-prior stories. 
        References 'news_behind_the_news_task' in tasks.yaml.
        """
        return Task(config=self.tasks_config["news_behind_the_news_task"])

    @task
    def write_newsletter_task(self) -> Task:
        """
        Uses newsletter_writer to assemble the final daily newsletter. 
        References 'write_newsletter_task' in tasks.yaml.
        """
        return Task(config=self.tasks_config["write_newsletter_task"])

    @task
    def editor_task(self) -> Task:
        """
        Final editorial pass:
        Uses editor_agent to remove repeated phrases,
        replace 'Bill Bonner' references with anonymity,
        and sign off with 'Wealth Protection Research Team.'
        References 'editor_task' in tasks.yaml.
        """
        return Task(config=self.tasks_config["editor_task"])

    @crew
    def crew(self) -> Crew:
        """
        Sequentially run all tasks:
          1) fetch_markets_task
          2) summarize_news_task
          3) news_behind_the_news_task
          4) write_newsletter_task
          5) editor_task
        """
        return Crew(
            agents=self.agents,
            tasks=[
                self.fetch_markets_task(),
                self.summarize_news_task(),
                self.news_behind_the_news_task(),
                self.write_newsletter_task(),
                self.editor_task(),
            ],
            process=Process.sequential,
            verbose=True
        )
